# Customer Support Triage Agent — slide outline

## 1. Support history loses context

**Key message:** Agents can spend time rediscovering an environment and
repeating troubleshooting when useful details are buried in older tickets.

**Suggested visual:** A simple “new issue / old ticket / missing context”
split-screen illustration. Treat this as the problem statement, not a measured
industry statistic.

## 2. A customer context workspace

**Key message:** Keep structured customer and ticket records in MySQL, retrieve
customer-scoped memories through Hindsight, and preview an advisory triage
result before acting.

**Suggested visual:** The customer profile with separate Hindsight memory and
MySQL ticket sections.

## 3. Demo: history to a new issue

**Key message:** Select a fictional customer, review prior outcomes and
troubleshooting, then preview context for a new issue without creating a
ticket.

**Suggested visual:** Three steps: customer profile → past tickets and memory →
triage preview.

## 4. Memory architecture

**Key message:** MySQL remains the source of truth; redacted support summaries
are retained and recalled from a Hindsight bank scoped to the account and
customer.

**Suggested visual:** MySQL ticket record flowing to
`account-{account_id}-customer-{customer_id}` in Hindsight, then relevant
memory returning to the same account's customer preview.

## 5. Technical stack

**Key message:** A lightweight browser UI calls a Flask JSON API; Flask uses
MySQL for records and Hindsight Cloud for memory operations.

**Suggested visual:** Browser → Flask → MySQL and Hindsight Cloud diagram.
Configuration is supplied through environment variables; show no key values.

## 6. Privacy boundaries and agent control

**Key message:** Signed-in accounts own customer records, Hindsight banks are
account-and-customer scoped, selected secret patterns are redacted from memory
copies, and support agents review suggestions themselves.

**Suggested visual:** Customer A and Customer B in separate memory banks, plus
a “Preview only — no action applied” callout.

**Be candid:** Redaction is best-effort, not a guarantee. Legacy customers
remain unassigned until an administrator explicitly assigns them.

## 7. Intended impact and next steps

**Key message:** The intended benefit is less repeated intake and better
continuity; impact has not yet been measured.

**Suggested visual:** A short roadmap: evaluate with agents, improve
similarity/relevance, then assess whether an LLM adds value to triage.
