# End-to-end demo walkthrough

This scenario uses fictional data only. It does not insert data automatically:
create records through the dashboard after checking whether the `(DEMO)`
customer and example tickets already exist. Reuse existing records on later
runs; do not reset the database or create duplicate tickets.

## Before the demo

1. Start local MySQL and configure the project-root `.env`, including
   `FLASK_SECRET_KEY`.
2. Set `HINDSIGHT_API_URL` and `HINDSIGHT_API_KEY` to the values for your
   Hindsight Cloud account. Never show or share the key.
3. In PowerShell from the project root:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   python -m backend.database.initialize
   ```

4. Start Flask from the project root with `python -m backend.app`, open
   <http://127.0.0.1:5000>, then create or sign in to a demo account. Customer
   and ticket records from an older installation remain unassigned until an
   administrator explicitly migrates ownership (see the README). For
   API/MySQL diagnostics, inspect `/api/health`; its Hindsight field reports
   configuration only and does not check Cloud connectivity.
5. If customer data is unavailable, check the signed-in account and MySQL
   before proceeding. If Hindsight memory capture or recall fails, check the
   Cloud URL/key and use the retry action after correcting configuration.

## Create or reuse the demo customer

Search the customer list for `sam.rivera@demo.invalid`. If it already exists,
select it and review its existing tickets; do not create another copy. If it
does not exist, create:

- **Name:** Sam Rivera (DEMO)
- **Email:** sam.rivera@demo.invalid
- **Company:** Northstar Analytics (DEMO)
- **Technical environment:** AWS ECS, Python 3.11, PostgreSQL 15, private subnet

The `.invalid` address is intentionally fictional and cannot receive email.

## Add or reuse the demo tickets

Before creating each ticket, check the selected customer's ticket list for the
same `(DEMO)` subject. Reuse a matching record if present.

### Historical ticket

- **Subject:** DEMO — CSV import times out over 50 MB
- **Description:** Imports above 50 MB time out after roughly 30 seconds;
  smaller files finish. First observed after increasing batch size.
- **Product/service:** Data import API
- **Environment:** AWS ECS, Python 3.11, PostgreSQL 15
- **Troubleshooting:** Checked ECS health checks and application latency;
  health checks pass. Confirmed the failure only occurs for large payloads.
- **Outcome:** The fictional support note says raising the client timeout to
  60 seconds allowed a retry to finish. Monitor before treating this as a
  permanent fix.
- **Status / priority:** Resolved / Medium

### Related ticket

- **Subject:** DEMO — Nightly report import hits timeout
- **Description:** Scheduled report imports occasionally time out around
  30 seconds when the payload is large.
- **Product/service:** Data import API
- **Environment:** AWS ECS, Python 3.11, PostgreSQL 15
- **Troubleshooting:** Confirmed the ECS health endpoint is healthy; timeout
  metrics rise for payloads above 50 MB. Outcome not confirmed.
- **Status / priority:** In progress / High

Each ticket is first stored in MySQL. If Hindsight is configured, the app then
retains a redacted support summary in the bank scoped to this account and
customer. The profile shows ticket records and recalled Hindsight memories in
separate sections. A memory-sync failure does not undo the saved ticket; use
**Retry pending** after resolving the service configuration.

## Preview triage

In the new-issue form for Sam Rivera, enter:

- **Subject:** DEMO — Monthly archive upload times out after 30 seconds
- **Description:** Uploads over 50 MB time out. Smaller files complete.
- **Product/service:** Data import API
- **Environment:** AWS ECS, Python 3.11, PostgreSQL 15
- **Troubleshooting attempted:** Confirmed the issue occurs only for large
  archives; smaller files work.

Review the preview without creating or changing a ticket. The current triage
implementation is rule-based, not LLM-generated. It may show similar ticket
IDs, their recorded outcomes, retrieved memory context, suggestions, questions,
and missing information. Suggestions are advisory and require agent review;
the app does not send responses or apply suggested actions.

## Safe shutdown and limitations

Stop Flask with `Ctrl+C`. The walkthrough does not stop or modify MySQL or
Hindsight Cloud. Do not use real customer details in the demo. Health status
does not prove Hindsight Cloud is reachable; a memory recall or ticket sync
request is needed to exercise that integration.
