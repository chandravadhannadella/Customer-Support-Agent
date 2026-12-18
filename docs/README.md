# Customer Support Triage Agent

> **Every customer, in context.**  
> A support workspace that brings customer history, persistent memory, and ticket triage together.

The Customer Support Triage Agent helps support teams continue conversations with context. It keeps customer and ticket records in MySQL, uses **Hindsight Cloud** to retain and recall customer-specific memories, and presents advisory triage suggestions for a human agent to review.

<!-- Add or replace these screenshots in docs/images/ -->
[![Customer support dashboard](docs/images/dashboard.png)](https://github.com/chandravadhannadella/Customer-Support-Agent/blob/main/docs/Images/Landingpage1.png?raw=true)

## At a glance

- **Customer and ticket records:** MySQL
- **Persistent customer memory:** Hindsight Cloud
- **Backend:** Python and Flask
- **Frontend:** HTML, CSS, and vanilla JavaScript
- **Triage:** Rule-based and advisory
- **Authentication:** Account signup and login with password hashing

## Why Hindsight?

A ticketing database stores complete records. But during a new support conversation, an agent needs to find the parts of that history that matter: the customer’s environment, earlier symptoms, troubleshooting already attempted, and whether a previous solution worked.

**Hindsight provides the persistent memory layer.** The application retains useful ticket context in Hindsight Cloud and recalls relevant memories for the same customer during support and triage. This helps the agent start with useful context instead of asking the customer to repeat their entire history.

The two storage systems have different roles:

| System | Role |
| --- | --- |
| **MySQL** | Source of truth for user accounts, customers, and full ticket records |
| **Hindsight Cloud** | Customer-scoped memory used to retain and recall relevant support context |

Each customer’s memory is isolated using an account-and-customer-specific Hindsight bank. Full ticket records remain in MySQL.

<!-- Suggested image: docs/images/hindsight-memory-flow.png -->
![Hindsight memory flow](docs/images/hindsight-memory-flow.png)

### Memory workflow

1. A support agent saves a ticket.
2. The ticket is committed to MySQL first.
3. The application sends useful support context to the customer’s Hindsight Cloud memory bank.
4. When the agent views that customer or previews triage, the application recalls relevant memories from that same bank.
5. The agent reviews the recorded context and advisory suggestions.

If Hindsight is unavailable, the ticket remains in MySQL and its memory sync can be retried. The app distinguishes saved ticket data from successfully synced memory.

## Features

- Account signup, login, and logout
- Passwords stored as scrypt hashes
- Profile avatar selection from local PNG files
- Account-scoped customer records and tickets
- Customer profiles with technical environment details
- Ticket history with status, priority, troubleshooting, and outcome
- Hindsight Cloud memory retain, recall, refresh, and retry
- Customer-specific memory banks scoped to the account
- Ticket triage based on recorded history and recalled memory
- Human-reviewed, rule-based triage suggestions
- Responsive dashboard with customer, memory, and ticket views

<!-- Suggested image: docs/images/customer-profile.png -->
![Customer profile and ticket history](docs/images/customer-profile.png)

<!-- Suggested image: docs/images/triage-preview.png -->
![Advisory triage preview](docs/images/triage-preview.png)

## How triage works

Triage combines the new issue with relevant MySQL ticket history and Hindsight memories. It can surface recorded environment details, similar tickets, troubleshooting already attempted, questions to ask, and possible next steps.

Triage is **rule-based in this version**. Hindsight Cloud supplies memory operations; it does not generate the triage recommendations. Suggestions are advisory, and the support agent remains responsible for deciding what to do. Previewing triage does not create a ticket or send a customer response.

## Technology

| Layer | Technology |
| --- | --- |
| Frontend | HTML, CSS, vanilla JavaScript |
| Backend | Python, Flask |
| Structured database | MySQL |
| Persistent memory | Hindsight Cloud |
| Python dependencies | Flask, `python-dotenv`, `mysql-connector-python`, `hindsight-client` |

## Architecture

```mermaid
flowchart LR
    Agent[Support agent]
    UI[HTML, CSS, JavaScript dashboard]
    API[Flask API]
    DB[(MySQL)]
    H[Hindsight Cloud]

    Agent --> UI
    UI --> API
    API --> DB
    API -->|Retain and recall customer-scoped memory| H
    DB -->|Customer and ticket history| API
    H -->|Relevant memories| API
    API -->|Profile, tickets, and advisory triage| UI
```

## Getting started

### Requirements

- Python 3.10 or newer
- MySQL Server 8.0 or newer
- A Hindsight Cloud account and an API key with memory-bank access
- Windows PowerShell

### 1. Create a virtual environment

Run these commands from the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation, allow it for the current terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 2. Configure environment variables

Create `.env` from the example if it does not already exist:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edit the project-root `.env` and enter your local MySQL settings, Hindsight Cloud API key, and a random Flask session secret. Keep the real values in `.env`; never commit or share that file.

Generate a session secret locally:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copy the generated value into `.env` as `FLASK_SECRET_KEY`. It must be at least 32 characters. Keep `.env.example` limited to placeholders.

Example configuration:

```env
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
FLASK_DEBUG=true
FLASK_SECRET_KEY=replace_with_a_random_secret_of_at_least_32_characters
SESSION_COOKIE_SECURE=false

MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=your_mysql_user
MYSQL_PASSWORD=your_local_mysql_password
MYSQL_DATABASE=customer_support

HINDSIGHT_API_URL=https://api.hindsight.ai
HINDSIGHT_API_KEY=your_hindsight_cloud_memory_api_key
HINDSIGHT_TIMEOUT_SECONDS=60
```

The application loads `.env` from the project root. The Hindsight URL above is the **memory API** endpoint. The hosted model inference URL is for inference requests and should not be used for this application’s memory retain or recall operations.

### 3. Start MySQL and initialize the schema

Make sure the MySQL server is running. Then initialize the project database and tables:

```powershell
python -m backend.database.initialize
```

The initializer creates the configured database if it is missing and creates required tables with non-destructive operations. It does not drop tables or delete existing rows.

The MySQL account needs permission to create the configured database when it does not exist, and to read and write the project tables. If you use a restricted account, an administrator can create the configured schema and grant that account the required database-level permissions.

### 4. Run the application

```powershell
python -m backend.app
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The API health endpoint is [http://127.0.0.1:5000/api/health](http://127.0.0.1:5000/api/health).

In VS Code, open the project root and use the provided **Customer Support Triage Agent** launch configuration if available. Running `backend/app.py` directly may bypass the package context; use `python -m backend.app` from the project root instead.

## Hindsight Cloud setup

1. Create or sign in to your Hindsight Cloud organization.
2. Create an API key with access to memory banks.
3. Set `HINDSIGHT_API_URL` and `HINDSIGHT_API_KEY` in the ignored project-root `.env`.
4. Restart Flask after changing environment variables.
5. Create or select a customer, save a ticket, then refresh that customer’s memory section to check the result.

The health endpoint reports whether Hindsight configuration is present; it does **not** verify that an outbound Hindsight Cloud request succeeded. Confirm memory sync through the ticket sync status and the customer’s recalled memory view.

Useful documentation:

- [Hindsight Cloud API integration](https://docs.hindsight.ai/cloud/api-integration/)
- [Hindsight Cloud cURL examples](https://docs.hindsight.ai/cloud/curl-examples/)
- [Hindsight Python SDK](https://github.com/hindsightai/hindsight/blob/main/hindsight-docs/docs/sdks/python.mdx)
- [Hindsight Memory Defense](https://github.com/hindsightai/hindsight/blob/main/hindsight-docs/docs/developer/memory-defense/index.md)

## Accounts, privacy, and existing records

- Each account owns its customer records.
- Tickets inherit the ownership of their customer.
- Customer, ticket, triage, retry, and memory operations are scoped to the authenticated account.
- Passwords are stored as scrypt hashes.
- Hindsight bank IDs include both the account and customer IDs.
- `.env` contains local secrets and should remain excluded from Git.

Existing customer rows from before account ownership was added remain unassigned by default. They are not automatically exposed to new accounts. Assign legacy records only after verifying the intended account and customer ownership in MySQL. If legacy ticket memories exist in older customer-only Hindsight banks, the account-scoped application does not query those banks.

For local development, use:

```env
SESSION_COOKIE_SECURE=false
```

For a deployment behind HTTPS, set `SESSION_COOKIE_SECURE=true` and use a production-grade secret management approach. Hosting and production deployment are outside the current prototype scope.

## Avatar images

Place PNG profile avatars in:

```text
frontend/assets/profile-icons/
```

The application discovers PNG files in that folder and offers them during signup and in the account profile. Use the actual filenames present in the folder; the avatar API accepts only available images. If the folder contains no PNGs, the UI falls back to initials.

## Demo flow

1. Start MySQL and run the database initializer.
2. Configure Hindsight Cloud in `.env`.
3. Start the Flask application and create or sign in to an account.
4. Add a customer with an environment such as AWS and a language/runtime version.
5. Add a fictional support ticket with the issue, attempted troubleshooting, and outcome.
6. Confirm the ticket is saved in MySQL and its memory sync succeeds.
7. Refresh Hindsight memories for that customer.
8. Preview triage for a related issue and review the history, context, and suggestions.

Use fictional demo records only. Do not present memory recall as successful unless the application shows that the memory was synced and returned.

## Project documentation

- [Demo walkthrough](docs/demo-walkthrough.md)
- [Presentation slide outline](presentation/slide-outline.md)
- [Demo script](presentation/demo-script.md)
- [Judge Q&A](presentation/judge-qa.md)
- [Architecture and data flow](presentation/architecture.md)

## Current scope and limitations

This project is a hackathon prototype. It includes account authentication, customer and ticket management, Hindsight Cloud memory, and rule-based triage previews.

The current version does not include LLM-generated triage, automatic customer replies, external ticketing integrations, or production hosting. Triage suggestions are advisory and require human review.

## License

MIT license
