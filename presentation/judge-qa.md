# Judge Q&A

### What problem are you solving?

Support agents may have to reconstruct a customer’s environment and prior
troubleshooting across separate tickets. This project brings customer records,
ticket history, remembered context, and an advisory preview into one workflow.
We have not measured time saved or support outcomes.

### Why use persistent memory rather than only ticket search?

Ticket records remain searchable structured data in MySQL. Hindsight adds a
customer-scoped recall path for context across ticket notes; it complements
ticket history rather than replacing it. The current triage’s ticket matching
is still a basic term-overlap heuristic, not semantic ticket search.

### What role does Hindsight play?

When configured, the app retains a redacted support summary after a ticket is
committed and requests relevant memories for the selected customer. The profile
shows recalled memories separately from MySQL ticket records. Hindsight is not
used to generate the triage recommendations.

### How are customer memories separated?

The app requires a signed-in account and scopes customer and ticket API
operations to that account's ownership. Hindsight bank IDs include both the
account and customer IDs (`account-{account_id}-customer-{customer_id}`), so
another account's banks are not used.

### What data remains in MySQL?

Customer profile fields and complete ticket records—including descriptions,
environment, troubleshooting, outcomes, status, priority, and timestamps—are
stored in MySQL. The `ticket_memory_sync` table tracks pending, synced, or
failed memory writes. Hindsight does not replace the structured source records.

### How does the human support agent stay in control?

Triage is a preview marked advisory. The agent reviews its references,
uncertainty, questions, and suggestions. Previewing does not create a ticket;
creating one is a separate action. The app does not send customer responses or
apply suggestions automatically.

### What happens if Hindsight Cloud is unavailable?

A ticket is committed to MySQL before memory sync. If the sync fails, the
failure is tracked and can be retried from the customer profile. Triage can
still use MySQL ticket history and reports when recalled memories were
unavailable. The memory panel can show a retrieval error. Health reports
whether Hindsight settings are present; it does not verify Cloud reachability.

### What is rule-based versus model-generated?

The app’s triage is rule-based: it compares issue terms with up to the 100 most
recent customer tickets, selects up to five matches using token overlap, and
builds suggestions and questions from recorded data. No LLM is configured for
triage, and no generated response feature exists. Hindsight is used for memory
retain/recall only.

### What would you build next?

Evaluate relevance and usefulness with support agents, improve ticket
retrieval based on that evaluation, and only then consider an optional
LLM-backed triage service. These are future work, not current features.

### What are the privacy limitations?

The app redacts selected credential patterns from the memory copy and enables
Hindsight’s sensitive-data redaction policy. Detection is best-effort: it is
not a guarantee that every secret or sensitive detail will be removed. Full
records remain in MySQL. Existing records from before accounts were added stay
unassigned until an administrator explicitly assigns them to an account. Use
fictional data for the demo.
