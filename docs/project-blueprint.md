# Project blueprint

## Goal

Build a support dashboard that gives agents useful customer context when a new
issue arrives. The planned experience will bring together past tickets,
technical environments, troubleshooting history, and solutions that worked.

## Technology roles

- **HTML, CSS, and vanilla JavaScript:** dashboard interface and browser behavior.
- **Python with Flask:** local web server and JSON API for customers and tickets.
- **Local MySQL:** persistence for customer profiles and structured support tickets.
- **Hindsight:** persistent customer-scoped memory for reported issues,
  technical environments, attempted troubleshooting, and recorded outcomes.
  Ticket records remain in MySQL; Hindsight supports contextual recall.
- **Rule-based triage service:** compares a new issue with the selected
  customer's memories and ticket history to produce an advisory preview. It
  does not create tickets or generate LLM recommendations.
- **Visual Studio Code:** project editing and local development environment.

Customer and ticket storage is implemented using MySQL. Ticket creation
captures a redacted memory in the customer's Hindsight bank. The profile view
can retrieve memories and retry failed writes; AI-powered triage is not
implemented yet.

## Main demo flow

1. An agent creates or selects a customer and reviews their profile.
2. The agent records a new support ticket with issue details, product,
   environment, priority, and any troubleshooting or resolution notes.
3. The customer profile presents their existing tickets and lets the agent open
   each ticket's full details.
4. The profile displays remembered context from prior tickets and lets the
   agent refresh it or retry any failed memory sync.
5. Before creating a ticket, the agent can preview a rule-based triage result
   with related history, recorded troubleshooting, questions, suggestions, and
   references. The agent reviews it and creates the ticket separately.

LLM-generated triage, suggested responses, dashboard authentication, and
external ticketing integrations are outside the current implementation.