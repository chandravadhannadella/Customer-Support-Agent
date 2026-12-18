# Demo script (about 4 minutes)

## Before presenting

Use the fictional `(DEMO)` customer and tickets below. They are not seeded by
the app: create them through the UI before the presentation if they are absent,
and reuse existing records on repeat runs. See the [demo walkthrough](../docs/demo-walkthrough.md)
for the complete sample ticket fields. Start MySQL, create `FLASK_SECRET_KEY`,
initialize the schema, and configure Hindsight Cloud in the ignored
project-root `.env`. Run `python -m backend.app` and open
<http://127.0.0.1:5000>. Create or sign in to a demo account. Existing records
from an older installation stay unassigned until an administrator explicitly
assigns them; do not imply they are included automatically. Do not display
`.env` or any credentials.

The dashboard does not show a decorative connection badge. Use customer-load
errors and the profile's memory feedback to check real actions. The
`/api/health` endpoint reports API/MySQL status and Hindsight configuration,
but does not test Cloud connectivity.

## Spoken script and exact UI sequence

### 0:00–0:35 — Set up the problem

“When a new support issue arrives, the agent needs more than the latest
message. They need the customer’s environment, what was already tried, and
whether a previous outcome was confirmed. This prototype keeps that context
close to the workflow. It does not automate support decisions.”

Point to the customer directory and selected-customer profile. If customer
records are unavailable, use the fallback below rather than pretending they
loaded.

### 0:35–1:20 — Select the fictional customer

In the customer search, find and select **Sam Rivera (DEMO)**. If this
account has no demo customer, click **Add customer** and enter:

- Name: `Sam Rivera (DEMO)`
- Email: `sam.rivera@demo.invalid`
- Company: `Northstar Analytics (DEMO)`
- Environment: AWS ECS, Python 3.11, PostgreSQL 15, private subnet

“This is fictional demo data. The profile keeps the recorded environment with
the customer.”

### 1:20–2:10 — Review history and memory

In **Tickets**, open the historical ticket **DEMO — CSV import times out over
50 MB**. Its sample notes say smaller files worked and a 60-second timeout
allowed a retry to finish; the note also says to monitor before treating that
as a permanent fix. A second sample, **DEMO — Nightly report import hits
timeout**, remains in progress with an unconfirmed outcome.

Close ticket details. Point out that full ticket records are labeled **MySQL**
and recalled context is labeled **Hindsight**. If needed, click **Refresh** in
the memories section.

“The memory copy preserves that these are recorded reports, not independently
verified facts. If a ticket’s memory write failed, the ticket remains in MySQL
and the profile offers **Retry pending**.”

### 2:10–3:35 — Preview a new issue

Click **New ticket** and enter:

- Subject: `DEMO — Monthly archive upload times out after 30 seconds`
- Description: `Uploads over 50 MB time out; smaller files complete.`
- Product/service: `Data import API`
- Environment: `AWS ECS, Python 3.11, PostgreSQL 15`
- Troubleshooting: `Confirmed the issue occurs only for large archives; smaller files work.`

Click **Preview triage**. Do not click **Save ticket**.

“The preview combines this customer’s recorded environment, relevant
customer-scoped memories when available, and similar tickets from MySQL. It
shows recorded troubleshooting and outcomes, suggested next steps, questions,
uncertainty, and references. Ticket similarity is a simple term-overlap rule;
this is not an AI diagnosis. The preview has not created a ticket.”

### 3:35–4:00 — Close with the boundary

“The agent decides what to do next. The app does not send a reply or apply a
suggestion. MySQL remains the source for full records; Hindsight provides
customer-scoped memory. We have not measured time savings yet.”

## Fallback narration

- **Hindsight Cloud unavailable or unconfigured:** Say that memory recall is
  not available. A ticket submission can still save to MySQL; the UI reports a
  sync failure and permits retry. Triage can use MySQL history and disclose
  that recalled memory was omitted. Do not claim Hindsight stored or returned
  anything.
- **MySQL unavailable:** Customer and ticket records cannot load, and the
  triage endpoint cannot build its result. Do not create a ticket or present
  the app as operating normally. Switch to the architecture slide and explain
  that the live database dependency is unavailable.

The API paths, if a judge asks: `GET /api/health`, `GET /api/customers`,
`POST /api/tickets`, and `POST /api/triage`. Account APIs require an
authenticated session and CSRF token. No API key or secret belongs in the
demo.
