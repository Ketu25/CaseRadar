"""USCIS case status tracker — Lambda entrypoint.

Checks a list of USCIS receipt numbers (read from SSM), diffs each against
the last known status in DynamoDB, and publishes an SNS notification only
when the status has changed.
"""

import json
import logging
import os
from datetime import datetime, timezone

import boto3
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

_dynamodb = boto3.resource("dynamodb")
_sns = boto3.client("sns")
_ssm = boto3.client("ssm")

USCIS_URL = "https://egov.uscis.gov/casestatus/mycasestatus.do"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
REQUEST_TIMEOUT_SECONDS = 15


class CaseStatusParsingError(Exception):
    """Raised when the USCIS response can't be parsed into a status."""


def _table():
    return _dynamodb.Table(os.environ["DYNAMODB_TABLE_NAME"])


def log_event(event, level=logging.INFO, **fields):
    logger.log(level, json.dumps({"event": event, **fields}))


def get_receipt_numbers():
    param_name = os.environ["RECEIPT_NUMBERS_PARAM"]
    response = _ssm.get_parameter(Name=param_name)
    raw_value = response["Parameter"]["Value"]
    receipt_numbers = [r.strip() for r in raw_value.split(",") if r.strip()]
    if not receipt_numbers:
        raise RuntimeError(f"SSM parameter {param_name} contained no receipt numbers")
    return receipt_numbers


def fetch_case_status_html(receipt_number):
    response = requests.post(
        USCIS_URL,
        data={"changeLocale": "", "appReceiptNum": receipt_number},
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/x-www-form-urlencoded",
        },
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.text


def parse_case_status(html):
    soup = BeautifulSoup(html, "html.parser")

    error_container = soup.find(id="formErrorMessages")
    if error_container is not None:
        message = error_container.get_text(strip=True)
        raise CaseStatusParsingError(f"USCIS returned an error page: {message[:200]}")

    status_container = soup.select_one("div.appointment-sec, div.current-status-sec")
    if status_container is None:
        raise CaseStatusParsingError(
            "Could not locate the status container — USCIS page structure may have changed"
        )

    title_el = status_container.find("h1")
    if title_el is None:
        raise CaseStatusParsingError(
            "Could not locate the status title (<h1>) — USCIS page structure may have changed"
        )

    detail_el = status_container.find("p")
    status_title = title_el.get_text(strip=True)
    status_detail = detail_el.get_text(strip=True) if detail_el else ""
    return status_title, status_detail


def get_previous_status(receipt_number):
    response = _table().get_item(Key={"receipt_number": receipt_number})
    item = response.get("Item")
    return item["status_title"] if item else None


def save_status(receipt_number, status_title, status_detail):
    _table().put_item(
        Item={
            "receipt_number": receipt_number,
            "status_title": status_title,
            "status_detail": status_detail,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
    )


def publish_notification(receipt_number, previous_status, status_title, status_detail):
    lines = [f"Receipt: {receipt_number}", ""]
    if previous_status:
        lines.append(f"Previous status: {previous_status}")
    else:
        lines.append("(first check — no previous status on record)")
    lines.append(f"New status: {status_title}")
    if status_detail:
        lines += ["", status_detail]

    _sns.publish(
        TopicArn=os.environ["SNS_TOPIC_ARN"],
        Subject="USCIS Status Update",
        Message="\n".join(lines),
    )


def check_receipt(receipt_number):
    html = fetch_case_status_html(receipt_number)
    # Diff on the status title only, not the full detail paragraph — the
    # detail text can carry dynamic phrasing/dates that don't reflect an
    # actual status change and would otherwise cause false-positive alerts.
    status_title, status_detail = parse_case_status(html)

    previous_status = get_previous_status(receipt_number)
    did_change = previous_status is None or previous_status != status_title

    log_event(
        "check_complete",
        receipt_number=receipt_number,
        status=status_title,
        previous_status=previous_status,
        changed=did_change,
    )

    if did_change:
        save_status(receipt_number, status_title, status_detail)
        publish_notification(receipt_number, previous_status, status_title, status_detail)

    return did_change


def lambda_handler(event, context):
    receipt_numbers = get_receipt_numbers()
    log_event("run_start", receipt_count=len(receipt_numbers))

    changed, unchanged, failed = [], [], []

    for receipt_number in receipt_numbers:
        try:
            (changed if check_receipt(receipt_number) else unchanged).append(receipt_number)
        except Exception as exc:
            log_event(
                "check_failed",
                level=logging.ERROR,
                receipt_number=receipt_number,
                error=str(exc),
            )
            logger.exception("Traceback for failed check of %s", receipt_number)
            failed.append(receipt_number)

    log_event("run_complete", changed=changed, unchanged=unchanged, failed=failed)

    if failed:
        # Re-raising marks this invocation as a Lambda error, which is what
        # the CloudWatch alarm (Phase 3) watches for — surfacing scraping
        # breakage or bad receipt numbers without ever sending a garbage
        # notification for the receipts that failed.
        raise RuntimeError(
            f"USCIS status check failed for {len(failed)} of {len(receipt_numbers)} "
            f"receipt(s): {failed}"
        )

    return {"changed": changed, "unchanged": unchanged}
