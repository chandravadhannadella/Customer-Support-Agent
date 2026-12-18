# Architecture and data flow

```mermaid
flowchart LR
    Browser["Browser UI<br/>HTML · CSS · vanilla JS"]
    Flask["Flask API<br/>session auth · customers · tickets · triage"]
    MySQL[("Local MySQL<br/>users · owned customers · tickets<br/>memory sync state")]
    Hindsight["Hindsight Cloud<br/>customer-scoped retain + recall"]
    Env["Project .env<br/>HINDSIGHT_API_URL<br/>HINDSIGHT_API_KEY"]

    Browser -->|"HTTP / JSON"| Flask
    Flask <-->|"CRUD + scoped history"| MySQL
    Flask -->|"Redacted ticket summary"| Hindsight
    Hindsight -->|"Relevant customer memories"| Flask
    Env -. "configuration only; no key values shown" .-> Flask
```

No separate LLM service is used by the app for triage.

## Ticket capture

1. The browser sends `POST /api/tickets` to Flask.
2. Flask validates the customer and commits the complete ticket and a pending
   `ticket_memory_sync` row to MySQL.
3. If Hindsight is configured, the memory service redacts selected secret
   patterns from the summary, then retains it in bank
   `account-{account_id}-customer-{customer_id}` with document ID
   `support-ticket-{ticket_id}`. The stable document ID and replace mode make
   retries update the same memory document.
4. The sync status is recorded. A Hindsight failure does not roll back the
   MySQL ticket; the UI reports failure and offers a retry.

MySQL keeps the complete customer and ticket records. Redaction applies to the
memory copy and does not erase source text from MySQL.

## New-issue triage

1. The browser sends the entered issue and selected customer ID to
   `POST /api/triage`. Previewing does not create a ticket.
2. Flask reads the signed-in account's customer's environment and up to 100
   recent tickets from MySQL, scoped by account ownership.
3. If that customer has synced memories, Flask requests recall from the same
   account-and-customer-scoped Hindsight bank. If recall fails, it continues
   with MySQL history and includes a memory-unavailable warning.
4. The rule-based service ranks ticket candidates using token overlap, returns
   up to five similar tickets, and builds advisory steps, questions,
   uncertainty, and references. No LLM-generated triage is used.

The health endpoint checks MySQL and whether the Hindsight URL/key are present;
it does not probe Hindsight Cloud. The session-authenticated Flask API scopes
customer and ticket operations to account ownership. Legacy customers remain
unassigned until an administrator explicitly assigns them; existing
`customer-{customer_id}` Hindsight banks are not queried by the account-scoped
application.
