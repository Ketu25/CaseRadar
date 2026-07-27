"""Tests for the check/notify flow with every AWS call stubbed out.

Nothing here touches real AWS or the real USCIS site.
"""

from unittest.mock import MagicMock, patch

import pytest
from conftest import load_fixture

import lambda_function


@pytest.fixture
def aws(monkeypatch):
    """Stub DynamoDB, SNS and SSM, and expose them for assertions."""
    table = MagicMock()
    table.get_item.return_value = {}  # no prior status by default

    sns = MagicMock()
    ssm = MagicMock()
    ssm.get_parameter.return_value = {"Parameter": {"Value": "MSC2190000000"}}

    monkeypatch.setattr(lambda_function, "_table", lambda: table)
    monkeypatch.setattr(lambda_function, "_sns", sns)
    monkeypatch.setattr(lambda_function, "_ssm", ssm)

    return MagicMock(table=table, sns=sns, ssm=ssm)


def _stub_status(html_fixture="case_received.html"):
    """Patch out the network call, returning a saved USCIS response."""
    return patch.object(
        lambda_function, "fetch_case_status_html", return_value=load_fixture(html_fixture)
    )


def _stored_status(title):
    return {"Item": {"receipt_number": "MSC2190000000", "status_title": title}}


def test_first_ever_check_saves_and_notifies(aws):
    aws.table.get_item.return_value = {}

    with _stub_status():
        result = lambda_function.lambda_handler({}, None)

    assert result == {"changed": ["MSC2190000000"], "unchanged": []}
    aws.table.put_item.assert_called_once()
    saved = aws.table.put_item.call_args.kwargs["Item"]
    assert saved["receipt_number"] == "MSC2190000000"
    assert saved["status_title"] == "Case Was Received"
    assert saved["updated_at"]

    aws.sns.publish.assert_called_once()
    published = aws.sns.publish.call_args.kwargs
    assert published["Subject"] == "USCIS Status Update"
    assert "first check" in published["Message"]
    assert "Case Was Received" in published["Message"]


def test_changed_status_notifies_with_before_and_after(aws):
    aws.table.get_item.return_value = _stored_status("Case Was Received")

    with _stub_status("case_approved.html"):
        result = lambda_function.lambda_handler({}, None)

    assert result["changed"] == ["MSC2190000000"]
    aws.table.put_item.assert_called_once()

    message = aws.sns.publish.call_args.kwargs["Message"]
    assert "Previous status: Case Was Received" in message
    assert "New status: Case Was Approved" in message


def test_unchanged_status_writes_nothing_and_stays_quiet(aws):
    aws.table.get_item.return_value = _stored_status("Case Was Received")

    with _stub_status("case_received.html"):
        result = lambda_function.lambda_handler({}, None)

    assert result == {"changed": [], "unchanged": ["MSC2190000000"]}
    aws.table.put_item.assert_not_called()
    aws.sns.publish.assert_not_called()


def test_checks_every_receipt_from_ssm(aws):
    aws.ssm.get_parameter.return_value = {
        "Parameter": {"Value": "MSC2190000000,EAC2190000001"}
    }

    with _stub_status():
        result = lambda_function.lambda_handler({}, None)

    assert result["changed"] == ["MSC2190000000", "EAC2190000001"]
    assert aws.sns.publish.call_count == 2


def test_one_bad_receipt_does_not_block_the_others(aws):
    """A failure on receipt #1 must not stop receipt #2 from being checked."""
    aws.ssm.get_parameter.return_value = {
        "Parameter": {"Value": "BADRECEIPT001,EAC2190000001"}
    }

    def fetch(receipt_number):
        if receipt_number == "BADRECEIPT001":
            return load_fixture("error_invalid_receipt.html")
        return load_fixture("case_received.html")

    with patch.object(lambda_function, "fetch_case_status_html", side_effect=fetch):
        # The good receipt is still processed, but the invocation is marked
        # failed so the CloudWatch alarm fires.
        with pytest.raises(RuntimeError, match="BADRECEIPT001"):
            lambda_function.lambda_handler({}, None)

    aws.sns.publish.assert_called_once()
    assert "EAC2190000001" in aws.sns.publish.call_args.kwargs["Message"]


def test_parsing_failure_never_notifies(aws):
    """If USCIS changes their markup we alarm — we don't email a garbage status."""
    with _stub_status("structure_changed.html"):
        with pytest.raises(RuntimeError):
            lambda_function.lambda_handler({}, None)

    aws.sns.publish.assert_not_called()
    aws.table.put_item.assert_not_called()


def test_network_failure_is_caught_and_alarmed(aws):
    import requests

    with patch.object(
        lambda_function,
        "fetch_case_status_html",
        side_effect=requests.Timeout("USCIS timed out"),
    ):
        with pytest.raises(RuntimeError, match="1 of 1"):
            lambda_function.lambda_handler({}, None)

    aws.sns.publish.assert_not_called()


def test_receipt_numbers_are_trimmed_and_blanks_dropped(aws):
    aws.ssm.get_parameter.return_value = {
        "Parameter": {"Value": " MSC2190000000 , ,EAC2190000001 "}
    }
    assert lambda_function.get_receipt_numbers() == ["MSC2190000000", "EAC2190000001"]


def test_empty_ssm_parameter_raises(aws):
    aws.ssm.get_parameter.return_value = {"Parameter": {"Value": "  "}}
    with pytest.raises(RuntimeError, match="no receipt numbers"):
        lambda_function.get_receipt_numbers()
