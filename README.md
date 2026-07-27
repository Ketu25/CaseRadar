# USCIS Case Status Tracker

Serverless AWS application that checks one or more USCIS case statuses 3x/day
and sends an email notification only when a status changes.

> Status: 🚧 Work in progress — built phase-by-phase. See [Architecture](#architecture) below as it fills in.

## Why

Manually refreshing the USCIS case status portal is tedious. This project
polls it on a schedule, diffs the result against the last known state, and
notifies me only on an actual change — no noise, no manual checking.

## ⚠️ Scraping is blocked — data source needs to change

Verified 2026-07-26: `egov.uscis.gov` is behind a Cloudflare bot challenge and
returns **403 Forbidden** ("Just a moment...") to any plain HTTP client. This
affects the entire domain, not just the case-status endpoint, so the
scrape-the-HTML approach this project was built around **does not work as
written** and would alarm on every scheduled run.

The supported replacement is the official
[USCIS Case Status API](https://developer.uscis.gov/api/case-status):

| | Scraping (current code) | Official API |
| --- | --- | --- |
| Endpoint | `POST egov.uscis.gov/casestatus/mycasestatus.do` | `GET api-int.uscis.gov/case-status/{receiptNumber}` |
| Auth | none | OAuth2 client credentials |
| Response | HTML to parse | JSON (`current_case_status_text_en`, history, form type) |
| Stability | breaks on any redesign | versioned contract |
| Access | blocked | sandbox self-serve; production needs a demo with USCIS |

Swapping to the API replaces `fetch_case_status_html()` and
`parse_case_status()` with an authenticated JSON call and drops the
`beautifulsoup4` dependency entirely. Everything else — the DynamoDB diff, SNS
notification, scheduling, IAM, and alarms — is unaffected.

## Architecture

_To be filled in after Phase 3 (Terraform infrastructure) lands._

Planned flow:

```
EventBridge Scheduler (3x/day, cron)
        │
        ▼
   AWS Lambda (Python 3.12)
   ├─ requests + BeautifulSoup layer
   ├─ reads receipt numbers from SSM Parameter Store
   ├─ POSTs to egov.uscis.gov/casestatus/mycasestatus.do
   ├─ parses status, diffs against DynamoDB
   ├─ writes new status to DynamoDB (on change)
   └─ publishes to SNS (on change) ──▶ Email notification
        │
        ▼
   CloudWatch Logs + Alarm (on repeated failures)
```

## Repo structure

```
.
├── lambda/           Lambda function source (Phase 2)
├── layers/           Python dependencies for the Lambda Layer
│   └── requirements.txt
├── terraform/         Infrastructure as code (Phase 3)
└── tests/            Local tests / dry-run scripts (Phase 4)
```

## Tech stack

- **Compute:** AWS Lambda, Python 3.12
- **Scheduling:** Amazon EventBridge Scheduler (cron, 3x/day, US Eastern)
- **Data store:** Amazon DynamoDB (on-demand billing)
- **Notifications:** Amazon SNS (email)
- **Config:** AWS SSM Parameter Store (receipt numbers)
- **IaC:** Terraform (region: `us-east-1`, local state)
- **Observability:** CloudWatch Logs (30-day retention) + CloudWatch Alarm on Lambda errors

## Local testing

No AWS account or deployment needed — every AWS call is stubbed.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest tests/ -q
```

`tests/dry_run.py` runs one real check end-to-end with DynamoDB and SNS
mocked, printing exactly what *would* be written and emailed:

```sh
# Parse a saved response — no network at all
.venv/bin/python tests/dry_run.py --html tests/fixtures/case_received.html

# Preview a change notification by simulating a stored previous status
.venv/bin/python tests/dry_run.py --html tests/fixtures/case_approved.html \
    --previous-status "Case Was Received"

# Against live USCIS (currently returns 403 — see the warning above)
.venv/bin/python tests/dry_run.py MSC2190000000
```

## Setup

_Deployment instructions land in Phase 5 once the Terraform is written and
local tooling (AWS CLI, Terraform) is confirmed installed and configured._

## Cost

Designed to stay within the AWS free tier: on-demand DynamoDB, 3 invocations/day,
no idle compute, 30-day log retention (not indefinite).

## Roadmap / what I'd change for production

_To be filled in during Phase 6 (portfolio polish)._
