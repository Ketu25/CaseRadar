# USCIS Case Status Tracker

Serverless AWS application that checks one or more USCIS case statuses 3x/day
and sends an email notification only when a status changes.

> Status: 🚧 Work in progress — built phase-by-phase. See [Architecture](#architecture) below as it fills in.

## Why

Manually refreshing the USCIS case status portal is tedious. This project
polls it on a schedule, diffs the result against the last known state, and
notifies me only on an actual change — no noise, no manual checking.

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

## Setup

_Deployment instructions land in Phase 5 once the Terraform is written and
local tooling (AWS CLI, Terraform) is confirmed installed and configured._

## Cost

Designed to stay within the AWS free tier: on-demand DynamoDB, 3 invocations/day,
no idle compute, 30-day log retention (not indefinite).

## Roadmap / what I'd change for production

_To be filled in during Phase 6 (portfolio polish)._
