<h1 align="center">Customer Support Triage Agent</h1>

<p align="center">
  <strong>Every customer, in context.</strong><br>
  Customer history, persistent memory, and thoughtful ticket triage in one workspace.
</p>

<p align="center">
  A support dashboard that combines MySQL ticket records with Hindsight Cloud memory
  to help agents review relevant customer context before responding.
</p>

<p align="center">
  <a href="https://github.com/chandravadhannadella/Customer_Support_Agent">
    <img src="https://img.shields.io/badge/GitHub-Repository-181717?logo=github" alt="GitHub repository">
  </a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/Backend-Flask-000000?logo=flask" alt="Flask backend">
  <img src="https://img.shields.io/badge/Database-MySQL-4479A1?logo=mysql&logoColor=white" alt="MySQL database">
  <img src="https://img.shields.io/badge/Memory-Hindsight%20Cloud-176B5B" alt="Hindsight Cloud memory">
  <img src="https://img.shields.io/badge/Frontend-HTML%20%7C%20CSS%20%7C%20JavaScript-E34F26" alt="HTML, CSS, and JavaScript frontend">
</p>

<p align="center">
  <a href="#preview">Preview</a> •
  <a href="#features">Features</a> •
  <a href="#how-it-works">How It Works</a> •
  <a href="#getting-started">Getting Started</a> •
  <a href="#technology">Technology</a> •
  <a href="#project-structure">Project Structure</a>
</p>

<hr>

> **Hackathon prototype:** Ticket triage is rule-based and advisory. Support agents review suggestions and decide what to do next.

# Customer Support Triage Agent

<p align="center">
  <img src="https://github.com/chandravadhannadella/Customer-Support-Agent/blob/main/docs/Images/Landingpage1.png?raw=true" alt="Customer Support Triage Agent landing page" width="100%">
</p>
<br>

<p align="center">
  <img src="https://github.com/chandravadhannadella/Customer-Support-Agent/blob/main/docs/Images/Landingpage1.png?raw=true" alt="Customer Support Triage Agent dashboard" width="100%">
</p>

<p align="center">
  <strong>Every customer, in context.</strong><br>
  Customer history, persistent memory, and ticket triage in one support workspace.
</p>
<br>

## Landing page

The landing page introduces the project and explains how it helps support agents continue customer conversations with context. It includes an overview of the workflow, a fictional demo example, and links to sign in or create an account.

## About this project

Customers often have to repeat their environment, symptoms, and troubleshooting history whenever they contact support. This project explores how persistent, customer-scoped memory can help support agents find useful context sooner.

The Customer Support Triage Agent stores customer and ticket records in MySQL, uses Hindsight Cloud to retain and recall relevant support memories, and presents advisory triage suggestions for an agent to review.

This is a hackathon prototype. Triage is rule-based, and support agents remain responsible for reviewing suggestions and deciding what to do next. The project is not an official Microsoft product and is not endorsed by Microsoft.

## Login and signup

<p align="center">
  <img src="https://github.com/chandravadhannadella/Customer-Support-Agent/blob/main/docs/Images/Createanaccount.png?raw=true" alt="Customer Support Triage Agent dashboard" width="100%">
</p>
<br>
<p align="center">
  <img src="https://github.com/chandravadhannadella/Customer-Support-Agent/blob/main/docs/Images/Loginpage.png?raw=true" alt="Customer Support Triage Agent dashboard" width="100%">
</p>
<br>

Users can create an account or log in to access the dashboard. Passwords are stored as scrypt hashes. Customer records, tickets, triage requests, and Hindsight memories are scoped to the signed-in account. Users can choose a profile avatar from the project’s PNG collection.

Place avatar PNG files in:

```text
frontend/assets/profile-icons/
```

The app uses images found in that folder. If none are available, the profile uses initials.

## Dashboard

<p align="center">
  <img src="https://github.com/chandravadhannadella/Customer-Support-Agent/blob/main/docs/Images/Dashboard1.png?raw=true" alt="Customer Support Triage Agent dashboard" width="100%">
</p>

The dashboard brings together:

- **Customer directory:** Search and select a customer belonging to the signed-in account.
- **Customer profile:** Review their contact details and technical environment.
- **Hindsight memories:** View context recalled for that customer, refresh results, and check ticket memory sync.
- **Tickets:** Review that customer’s saved ticket history, statuses, priorities, and outcomes.
- **Ticket triage:** Preview an advisory summary based on the new issue, recorded ticket history, and available Hindsight memories.

The dashboard uses real application data. When a customer has no tickets or memories, it shows an empty state instead of sample records.

## How the project works

1. A user signs in and selects a customer.
2. The dashboard loads that customer’s profile and ticket records from MySQL.
3. When the agent saves a ticket, the ticket is stored in MySQL first.
4. The application sends useful support context to the customer’s Hindsight Cloud memory bank.
5. When the agent refreshes memories or previews triage, the app recalls context from that same customer-specific bank.
6. The triage preview combines available memories with MySQL ticket history and displays advisory next steps for human review.

If a Hindsight sync fails, the ticket remains saved in MySQL and can be retried. A configuration status alone does not confirm a successful Hindsight connection; check the sync result and recalled memories.

## Hindsight Cloud

**Hindsight is the project’s persistent memory layer.** It helps the application retain and recall useful context across support interactions, such as the customer’s environment, prior issues, troubleshooting attempts, and recorded outcomes.

MySQL remains the source of truth for customer profiles and complete ticket records. Hindsight stores and recalls customer-scoped memory used to provide context during later support work.

Each memory bank is scoped to the signed-in account and customer. This prevents the app from intentionally using another customer’s memory when retrieving context.

The application uses the Hindsight Cloud **memory API** for retain and recall. It does not use the hosted model inference endpoint for ticket triage. Triage is rule-based in this version; Hindsight provides memory, not generated recommendations.

Configure Hindsight Cloud in the project-root `.env` file:

```env
HINDSIGHT_API_URL=https://api.hindsight.ai
HINDSIGHT_API_KEY=your_hindsight_cloud_memory_api_key
HINDSIGHT_TIMEOUT_SECONDS=60
```

Keep the API key private. Do not commit `.env`, include its contents in screenshots, or paste the key into chat. The project’s health endpoint reports whether settings are present, but does not by itself verify a successful Cloud API request.

<h2 align="center">Project Architecture</h2>

<table>
  <tr>
    <th colspan="3" align="center">CUSTOMER SUPPORT TRIAGE AGENT</th>
  </tr>
  <tr>
    <td align="center"><strong>Support Agent</strong></td>
    <td align="center">→</td>
    <td align="center"><strong>Web Dashboard</strong><br>HTML · CSS · JavaScript</td>
  </tr>
  <tr>
    <td colspan="3" align="center">↓</td>
  </tr>
  <tr>
    <td colspan="3" align="center"><strong>Flask API</strong><br>Authentication · Customer requests · Ticket triage</td>
  </tr>
  <tr>
    <td colspan="3" align="center">↙　　　　　　　　　　　　　↘</td>
  </tr>
  <tr>
    <td align="center">
      <strong>MySQL</strong><br>
      Customer profiles<br>
      Complete ticket records
    </td>
    <td align="center"><strong>Flask connects to both services</strong></td>
    <td align="center">
      <strong>Hindsight Cloud</strong><br>
      Customer-scoped memory<br>
      Retain · Recall
    </td>
  </tr>
  <tr>
    <td colspan="3" align="center">
      MySQL history + Hindsight memories → advisory triage shown to the support agent
    </td>
  </tr>
</table>

## Technology used

| Area | Technology |
| --- | --- |
| Frontend | HTML, CSS, vanilla JavaScript |
| Backend | Python, Flask |
| Customer and ticket database | MySQL |
| Persistent memory | Hindsight Cloud |
| Python packages | Flask, `python-dotenv`, `mysql-connector-python`, `hindsight-client` |

## Requirements

- Python 3.10 or newer
- MySQL Server 8.0 or newer
- Hindsight Cloud account and API key with memory-bank access
- Windows PowerShell

## Setup and run

Run these steps from the project root.

### 1. Create the Python environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell prevents activation, allow it for the current terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 2. Create `.env`

Copy the example file if needed:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Generate a random Flask session secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copy the generated value into `.env` as `FLASK_SECRET_KEY`. Keep the secret private; it should be at least 32 characters long.

Set the local MySQL and Hindsight Cloud values in `.env`. For local development, use settings similar to:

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

Do not commit `.env`. Keep placeholders only in `.env.example`.

### 3. Initialize the database

Start MySQL Server, then run:

```powershell
python -m backend.database.initialize
```

The initializer creates the configured project database and required tables if they are missing. It uses non-destructive operations and does not drop tables or delete existing rows. The MySQL account needs permission to create the configured database if it does not exist and to read and write the project tables.

Existing customer records that have not been assigned to an account remain unassigned by default. They are not automatically shown to newly registered users. Assign legacy records only after verifying the intended account and ownership in MySQL.

### 4. Start Flask

```powershell
python -m backend.app
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The API health endpoint is [http://127.0.0.1:5000/api/health](http://127.0.0.1:5000/api/health).

Restart Flask after changing `.env` values. Run the app from the project root so Python loads the application package correctly.

## Demo flow

1. Start MySQL and initialize the database.
2. Configure the Flask secret and Hindsight Cloud settings in `.env`.
3. Start the app and create or log in to an account.
4. Add a customer with a technical environment.
5. Save a fictional support ticket with the issue, troubleshooting steps, and outcome.
6. Confirm the ticket is saved and its memory sync succeeds.
7. Refresh the customer’s Hindsight memories.
8. Preview triage for a related issue and review the returned context and suggestions.

Use fictional customer data during presentations. Do not claim that a ticket’s context was remembered unless the sync succeeded and the memory is visible in the customer’s memory view.

## Current limitations

- Triage is rule-based and advisory.
- Hindsight Cloud is used for memory retain and recall, not for generating triage recommendations.
- The app does not automatically send customer responses or apply triage suggestions.
- External ticketing integrations and production hosting are not included.

## Project documents

- [Demo walkthrough](docs/demo-walkthrough.md)
- [Presentation slide outline](presentation/slide-outline.md)
- [Demo script](presentation/demo-script.md)
- [Judge Q&A](presentation/judge-qa.md)
- [Architecture and data flow](presentation/architecture.md)

## License

Add the project’s chosen license here before publishing the repository.
