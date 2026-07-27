#!/usr/bin/env python3
"""Run a real check locally with every AWS write stubbed out.

Hits the live USCIS site (or a saved HTML file) and prints exactly what would
be written to DynamoDB and published to SNS — without touching either, and
without deploying anything.

    # Check a real receipt number against live USCIS
    python tests/dry_run.py MSC2190000000

    # ...and save the response as a test fixture
    python tests/dry_run.py MSC2190000000 --save-html tests/fixtures/case_received.html

    # Re-parse a saved response, no network at all
    python tests/dry_run.py --html tests/fixtures/case_received.html

    # Pretend DynamoDB already holds a status, to preview a change notification
    python tests/dry_run.py MSC2190000000 --previous-status "Case Was Received"
"""

import argparse
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "lambda"))

# Must be set before importing lambda_function — it builds boto3 clients at
# import time, and boto3 needs a region even though we never call AWS here.
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("DYNAMODB_TABLE_NAME", "dry-run-table")
os.environ.setdefault("SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:000000000000:dry-run")
os.environ.setdefault("RECEIPT_NUMBERS_PARAM", "/dry-run/receipt-numbers")

import lambda_function  # noqa: E402


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("receipt_number", nargs="?", help="USCIS receipt number to check")
    parser.add_argument("--html", type=Path, help="Parse this saved HTML file instead of calling USCIS")
    parser.add_argument("--save-html", type=Path, help="Write the fetched HTML here (for use as a fixture)")
    parser.add_argument(
        "--previous-status",
        help="Simulate this status already being stored in DynamoDB",
    )
    return parser


def main():
    args = build_parser().parse_args()
    if not args.receipt_number and not args.html:
        build_parser().error("give a receipt_number, or --html to parse a saved response")

    receipt_number = args.receipt_number or "(from-file)"

    # Stub every AWS call. Reads return the simulated previous status; writes
    # are recorded so we can print them instead of performing them.
    table, sns = MagicMock(), MagicMock()
    table.get_item.return_value = (
        {"Item": {"receipt_number": receipt_number, "status_title": args.previous_status}}
        if args.previous_status
        else {}
    )
    lambda_function._table = lambda: table
    lambda_function._sns = sns

    if args.html:
        print(f"Reading saved response: {args.html}")
        html = args.html.read_text()
        lambda_function.fetch_case_status_html = lambda _receipt: html
    else:
        print(f"POSTing to {lambda_function.USCIS_URL} for {receipt_number} ...")
        real_fetch = lambda_function.fetch_case_status_html

        def fetch_and_maybe_save(receipt):
            body = real_fetch(receipt)
            if args.save_html:
                args.save_html.write_text(body)
                print(f"Saved {len(body):,} bytes of HTML to {args.save_html}")
            return body

        lambda_function.fetch_case_status_html = fetch_and_maybe_save

    print("-" * 60)
    try:
        changed = lambda_function.check_receipt(receipt_number)
    except Exception as exc:
        print(f"\nFAILED: {type(exc).__name__}: {exc}")
        print("\nIn production this counts as a failed invocation and trips the CloudWatch alarm.")
        return 1

    print("-" * 60)
    if not changed:
        print("Status unchanged — no DynamoDB write, no SNS publish. Nothing would happen.")
        return 0

    print("Status CHANGED. In production this would:")
    if table.put_item.called:
        print("\n  [DynamoDB put_item]")
        for key, value in table.put_item.call_args.kwargs["Item"].items():
            print(f"    {key}: {value}")
    if sns.publish.called:
        published = sns.publish.call_args.kwargs
        print(f"\n  [SNS publish] Subject: {published['Subject']}")
        for line in published["Message"].splitlines():
            print(f"    {line}")
    print("\n(No AWS calls were actually made.)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
