"""Tests for parse_case_status() — no AWS, no network."""

import pytest
from conftest import load_fixture

import lambda_function
from lambda_function import CaseStatusParsingError, parse_case_status


def test_parses_in_progress_case():
    title, detail = parse_case_status(load_fixture("case_received.html"))
    assert title == "Case Was Received"
    assert detail.startswith("On March 4, 2025, we received your Form I-485")


def test_parses_approved_case():
    title, detail = parse_case_status(load_fixture("case_approved.html"))
    assert title == "Case Was Approved"
    assert "we approved your Form I-485" in detail


def test_uscis_error_page_raises_with_message():
    with pytest.raises(CaseStatusParsingError) as exc:
        parse_case_status(load_fixture("error_invalid_receipt.html"))
    assert "Receipt Number entered is not valid" in str(exc.value)


def test_missing_status_container_raises():
    """A USCIS redesign should fail loudly, not return a garbage status."""
    with pytest.raises(CaseStatusParsingError, match="status container"):
        parse_case_status(load_fixture("structure_changed.html"))


def test_missing_title_raises():
    with pytest.raises(CaseStatusParsingError, match="status title"):
        parse_case_status(load_fixture("missing_title.html"))


def test_empty_response_raises():
    with pytest.raises(CaseStatusParsingError):
        parse_case_status("")


def test_detail_is_optional():
    """A status with no <p> should still parse — the title is what we diff on."""
    html = '<div class="current-status-sec"><h1>Case Was Approved</h1></div>'
    title, detail = parse_case_status(html)
    assert title == "Case Was Approved"
    assert detail == ""


def test_appointment_sec_container_also_supported():
    html = '<div class="appointment-sec"><h1>Fingerprints Were Taken</h1><p>Detail.</p></div>'
    title, _ = parse_case_status(html)
    assert title == "Fingerprints Were Taken"


def test_request_uses_realistic_user_agent():
    """USCIS blocks obvious bot traffic; keep a browser-like UA."""
    assert "Mozilla/5.0" in lambda_function.USER_AGENT
    assert "python-requests" not in lambda_function.USER_AGENT.lower()
