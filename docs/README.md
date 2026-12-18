# Customer Support Triage Agent

A local support dashboard for customer and ticket management, customer-scoped
Hindsight memory, and rule-based ticket triage previews. Customer and ticket
records remain in MySQL.

## Requirements

- Python 3.10 or newer
- MySQL Server 8.0 or newer, running locally
- A Hindsight Cloud API URL and API key
- Windows PowerShell

The Python dependencies include Flask, `python-dotenv`, and
`mysql-connector-python` for MySQL connectivity. The Flask app also uses the
official `hindsight-client` Python SDK.

## Python setup

Run these commands from the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

If PowerShell prevents virtual-environment activation, allow it for the current
terminal session and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## MySQL setup

Start the local MySQL Server. Confirm that `MYSQL_HOST`, `MYSQL_PORT`, and
`MYSQL_DATABASE` in `.env` point to the intended local instance and project
schema. The initializer connects to MySQL without selecting a schema, creates
only the configured schema if it is missing, then creates the required tables
from `backend/database/schema.sql`. It uses `CREATE TABLE IF NOT EXISTS` and
does not drop tables or delete existing rows.

The configured MySQL account needs permission to create the configured
database when it is missing, and permission to create/read/write tables inside
that database. For a restricted application account, use MySQL Workbench as an
administrator to create only the schema named by `MYSQL_DATABASE` (the default
is `customer_support`) if it does not exist, then grant the app account
database-scoped privileges:

```sql
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON customer_support.* TO 'support_app'@'127.0.0.1';
```

If you change `MYSQL_DATABASE` or the account/host, use those exact values in
the Workbench grant. Keep credentials only in `.env`; `.env.example` contains
placeholders, and `.gitignore` excludes `.env`.

From the project root, activate the project environment and initialize:

```powershell
.\.venv\Scripts\Activate.ps1
python -m backend.database.initialize
```

The initializer is repeatable. It reports whether the configured database
already existed or was created, and which required tables were created or
already present. If the configured account cannot create the database, create
only that target schema in Workbench or ask an administrator to do so; do not
switch the app to another schema.

## Run

From the project root with the virtual environment active, initialize first
and then start Flask:

```powershell
python -m backend.database.initialize
python -m backend.app
```

In VS Code, open the project root folder and press F5, then select
**Customer Support Triage Agent**. Its launch configuration runs the app as a
module from the project root; do not use **Run Python File** on
`backend/app.py`, which executes it outside its package context.

Open <http://127.0.0.1:5000>. The API health check is at
<http://127.0.0.1:5000/api/health>.

The app reads `FLASK_HOST`, `FLASK_PORT`, `FLASK_DEBUG`, `FLASK_SECRET_KEY`,
`SESSION_COOKIE_SECURE`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`,
`MYSQL_PASSWORD`, and `MYSQL_DATABASE` from `.env`.
The project loads `.env` by its absolute project-root path, independently of
the shell's current directory. The development defaults use `127.0.0.1:3306`
and the `customer_support` database.

## Accounts, privacy, and avatars

The public landing page is at <http://127.0.0.1:5000/>. Create an account or
log in there to reach the dashboard. Passwords are stored as scrypt hashes.
Customer records are owned by one account; tickets inherit their customer's
ownership, and triage, retry, and Hindsight recall use that same ownership
scope. Hindsight bank IDs include both the account and customer IDs.

Before starting the app, create a local Flask session secret. This command
preserves an existing secret of at least 32 characters, otherwise it replaces
the placeholder or adds a generated value. It does not print the secret:

```powershell
@'
from pathlib import Path
import secrets

path = Path(".env")
lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
existing = next(
    (line.split("=", 1)[1].strip().strip('"').strip("'")
     for line in lines if line.startswith("FLASK_SECRET_KEY=")),
    "",
)
lines = [line for line in lines if not line.startswith("FLASK_SECRET_KEY=")]
secret = existing if len(existing) >= 32 else secrets.token_urlsafe(48)
lines.append(f"FLASK_SECRET_KEY={secret}")
path.write_text("\n".join(lines) + "\n", encoding="utf-8")
'@ | python -
```

`FLASK_SECRET_KEY` must be a random value of at least 32 characters. Keep it
only in the ignored `.env`. For a production deployment behind HTTPS, set
`SESSION_COOKIE_SECURE=true`; local HTTP development uses `false`. Session
cookies are HttpOnly and SameSite=Lax.

Apply the non-destructive schema migration from the project root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m backend.database.initialize
```

The initializer creates the `users` table if needed and adds a nullable
`customers.owner_user_id` column, index, and foreign key without dropping
tables or changing customer/ticket rows. Existing customers remain unassigned
and are hidden from every account until an administrator explicitly assigns
them. New signups do not inherit legacy records automatically. To assign
legacy customers to an initial account:

1. Apply the migration and create the intended account through **Create
   account**.
2. In MySQL Workbench, find and verify that account's numeric ID:

   ```sql
   SELECT id, email FROM users WHERE email = 'agent@example.com';
   ```

3. Replace `123` below with the verified ID and run this transaction only if
   you intend to assign **all currently unassigned customers** to that account.
   It also marks those customers' ticket memory records pending so their old
   customer-only Hindsight memories are not used; the normal retry action
   writes ticket memories into the new account-scoped bank.

   ```sql
   SET @owner_user_id = 123;
   START TRANSACTION;
   UPDATE customers
      SET owner_user_id = @owner_user_id
    WHERE owner_user_id IS NULL;
   UPDATE ticket_memory_sync AS s
   JOIN tickets AS t ON t.id = s.ticket_id
   JOIN customers AS c ON c.id = t.customer_id
      SET s.status = 'pending', s.last_error_code = NULL
    WHERE c.owner_user_id = @owner_user_id;
   COMMIT;
   ```

For a selected subset instead of all unassigned customers, review their IDs
first and add `AND id IN (...)` to the customer update; use the same selected
customers when resetting their sync rows. Do not assign records to a public or
shared account. Existing Hindsight banks named `customer-{id}` are left
untouched and are not queried by account-scoped users.

Avatar selection automatically uses PNG files found in
`frontend/assets/profile-icons/`. The current project includes 18 PNGs named
`Upstream.png` and `Upstream-1.png` through `Upstream-17.png`. To add more,
place PNG files in that folder; only filenames present there are accepted by
the authenticated avatar API. If the folder has no PNGs, signup and profile
controls fall back to initials.

Run the app from the project root after creating the secret and applying the
migration:

```powershell
python -m backend.app
```

## Hindsight Cloud configuration

The app sends memory retain and recall requests to the configured Hindsight
Cloud API. No local Hindsight server is needed. In the project-root `.env`, set
the Hindsight Cloud memory API base URL and its API key:

```powershell
HINDSIGHT_API_URL=https://api.hindsight.ai
HINDSIGHT_API_KEY=your_hindsight_cloud_api_key
HINDSIGHT_TIMEOUT_SECONDS=60
```

The image's `https://inference.hindsight.ai/v1` URL is for hosted model
inference (its example calls `/rerank`), not the persistent memory API used by
this app. The current triage is rule-based and does not call the inference API.
Keep `HINDSIGHT_API_URL` set to the memory API above. Put the API key issued
for Hindsight Cloud memory access in the local `.env`; do not paste it into
source files, command history, screenshots, or chat. `.env` is ignored by Git
and `.env.example` contains a placeholder only. The app loads `.env` from the
project root regardless of the launch directory.

The `/api/health` endpoint reports API and MySQL availability, and whether
Hindsight settings are present; it does not make an outbound Cloud health
request. Hindsight is contacted when a ticket is saved or when customer memory
is retrieved. The app creates or updates the customer's isolated memory bank
before configuring its redaction policy and retaining a ticket. Tickets are
committed to MySQL first; a Hindsight failure leaves the ticket intact and can
be retried from the customer profile. Account-created ticket memories use an
account-and-customer-specific bank.

Start the app from the project root after configuring MySQL and Hindsight:

```powershell
.\.venv\Scripts\Activate.ps1
python -m backend.database.initialize
python -m backend.app
```

Open <http://127.0.0.1:5000>.

See the Hindsight [Python SDK](https://github.com/hindsightai/hindsight/blob/main/hindsight-docs/docs/sdks/python.mdx)
and [Memory Defense documentation](https://github.com/hindsightai/hindsight/blob/main/hindsight-docs/docs/developer/memory-defense/index.md).

Hindsight memory capture and recall, account authentication, customer data
isolation, profile avatars, and rule-based ticket triage are included.
AI-powered ticket triage, LLM-generated recommendations, suggested responses,
and external ticketing integrations are not implemented.

## Ticket triage

On a selected customer, open **New ticket**, enter the issue details, then
choose **Preview triage** to retrieve relevant customer-scoped Hindsight
memories and compare the issue with that customer's recorded ticket history.
The preview shows the reported issue, recorded environment and memories,
similar ticket outcomes and attempted steps, questions to ask, suggested next
steps, uncertainty, and source references. It is advisory and does not create
a ticket; choose **Save ticket** separately to save one.

The authenticated `POST /api/triage` endpoint accepts a JSON body with
`customer_id`, `subject`, and `issue_description`; optional fields are
`product_or_service`, `environment_details`, and `troubleshooting_steps`.
Requests require the signed-in session and its CSRF token. Use **Preview
triage** in the dashboard to submit a correctly scoped request.

Triage is rule-based in this version. The app has no configured LLM integration;
Hindsight Cloud is used only for memory operations, not for generating triage
recommendations. Ticket similarity is estimated using overlapping terms, and
suggestions are clearly labeled as advisory. If Hindsight is unavailable, the
endpoint still returns a preview from MySQL ticket history and reports that
recalled memory was not included. No new environment variables are required
for triage. Future LLM-generated triage can be configured later behind the
triage service using explicit model-provider settings.

## End-to-end demo

Use the [demo walkthrough](docs/demo-walkthrough.md) for a clearly labeled
fictional customer and ticket scenario. It guides you through the status
indicator, customer creation, ticket capture, Hindsight recall, and triage
preview. It does not seed or reset the database; on repeat demos, reuse the
existing `(DEMO)` customer and tickets rather than creating duplicates.

## Hackathon presentation

- [Slide outline](presentation/slide-outline.md)
- [3–5 minute demo script](presentation/demo-script.md)
- [Judge Q&A](presentation/judge-qa.md)
- [Architecture diagram and data flow](presentation/architecture.md)

### Demo preparation checklist

- Start local MySQL, generate `FLASK_SECRET_KEY`, and run
  `python -m backend.database.initialize`.
- Configure `HINDSIGHT_API_URL` and `HINDSIGHT_API_KEY` in the ignored
  project-root `.env`. Never show or share `.env`; `/api/health` reports
  configuration presence, not live Hindsight Cloud connectivity.
- Start Flask with `python -m backend.app`, open
  <http://127.0.0.1:5000>, and create or sign in to an account. Existing
  customer records stay unassigned unless an administrator explicitly assigns
  them. Optionally inspect `/api/health` for API/MySQL diagnostics.
- Use only fictional `(DEMO)` records. Search for the demo customer and ticket
  subjects first; reuse them rather than creating duplicates.
- Before presenting memory, confirm the prior tickets have synced and use
  **Refresh** in the Hindsight memories section. If Hindsight is unavailable,
  use the documented fallback and do not claim memory recall succeeded.
- Preview triage in advance. Point out that it is rule-based and advisory, and
  that **Preview triage** does not create a ticket.
- Keep suggestions under human review; the app does not send responses or
  automatically apply actions.