import re

from backend.database.connection import get_connection
from backend.services.customer_memory_service import (
    recall_memories,
    redact_sensitive_text,
)
from backend.services.hindsight_service import HindsightServiceError

WORD_PATTERN = re.compile(r"[a-z0-9][a-z0-9._+-]{1,}")
STOP_WORDS = {
    "about", "after", "also", "and", "are", "been", "before", "being",
    "but", "can", "could", "does", "during", "each", "from", "have", "into",
    "issue", "just", "more", "most", "only", "other", "our", "please",
    "same", "some", "such", "than", "that", "their", "them", "then",
    "there", "these", "they", "this", "those", "through", "under", "user",
    "using", "was", "were", "when", "where", "which", "while", "with",
    "would", "your",
}
MAX_HISTORY_ROWS = 100
MAX_SIMILAR_TICKETS = 5


def _tokens(value):
    return {
        token
        for token in WORD_PATTERN.findall((value or "").lower())
        if token not in STOP_WORDS and (not token.isdigit() or len(token) >= 3)
    }


def _ticket_text(ticket):
    return " ".join(
        ticket.get(field) or ""
        for field in (
            "subject",
            "issue_description",
            "product_or_service",
            "environment_details",
            "troubleshooting_steps",
            "resolution",
        )
    )


def _similar_tickets(issue, tickets):
    issue_tokens = _tokens(" ".join(value for value in issue.values() if value))
    if not issue_tokens:
        return []

    ranked = []
    for ticket in tickets:
        ticket_tokens = _tokens(_ticket_text(ticket))
        shared = issue_tokens & ticket_tokens
        if len(shared) < 2:
            continue
        score = len(shared) / len(issue_tokens | ticket_tokens)
        if score < 0.04:
            continue
        ranked.append((score, ticket))

    ranked.sort(key=lambda result: (result[0], result[1]["id"]), reverse=True)
    return [
        {
            "id": ticket["id"],
            "subject": redact_sensitive_text(ticket["subject"]),
            "status": ticket["status"],
            "environment": redact_sensitive_text(ticket["environment_details"] or ""),
            "troubleshooting_steps": redact_sensitive_text(
                ticket["troubleshooting_steps"] or ""
            ),
            "outcome": redact_sensitive_text(ticket["resolution"] or ""),
        }
        for _, ticket in ranked[:MAX_SIMILAR_TICKETS]
    ]


def _memory_references(memories):
    references = []
    for memory in memories:
        document_id = memory.get("document_id")
        if not document_id:
            continue
        match = re.fullmatch(r"support-ticket-(\d+)", str(document_id))
        references.append(
            {
                "type": "memory",
                "id": str(document_id),
                "label": f"Ticket #{match.group(1)} memory" if match else "Customer memory",
            }
        )
    return references


def build_rule_based_triage(account_id, customer_id, issue):
    connection = get_connection()
    try:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, technical_environment FROM customers "
                "WHERE id = %s AND owner_user_id = %s",
                (customer_id, account_id),
            )
            customer = cursor.fetchone()
            if customer is None:
                return None

            cursor.execute(
                "SELECT t.id, t.subject, t.issue_description, t.product_or_service, "
                "t.environment_details, t.troubleshooting_steps, t.resolution, "
                "t.status, t.created_at "
                "FROM tickets AS t JOIN customers AS c ON c.id = t.customer_id "
                "WHERE t.customer_id = %s AND c.owner_user_id = %s "
                "ORDER BY t.created_at DESC, t.id DESC LIMIT %s",
                (customer_id, account_id, MAX_HISTORY_ROWS),
            )
            tickets = cursor.fetchall()
            cursor.execute(
                "SELECT COUNT(*) AS synced_count FROM ticket_memory_sync AS s "
                "JOIN tickets AS t ON t.id = s.ticket_id "
                "JOIN customers AS c ON c.id = t.customer_id "
                "WHERE t.customer_id = %s AND c.owner_user_id = %s "
                "AND s.status = 'synced'",
                (customer_id, account_id),
            )
            has_synced_memory = cursor.fetchone()["synced_count"] > 0
    finally:
        connection.close()

    memories = []
    memory_warning = None
    if has_synced_memory:
        recall_query = redact_sensitive_text(
            " ".join(value for value in issue.values() if value)
        )
        try:
            memories = recall_memories(account_id, customer_id, recall_query[:1000])
        except HindsightServiceError:
            memory_warning = (
                "Hindsight could not be reached. This preview uses MySQL ticket "
                "history and does not include recalled memories."
            )

    for memory in memories:
        memory["text"] = redact_sensitive_text(memory.get("text") or "")
        memory["context"] = redact_sensitive_text(memory.get("context") or "")

    similar_tickets = _similar_tickets(issue, tickets)
    current_attempts = (
        [redact_sensitive_text(issue["troubleshooting_steps"])]
        if issue.get("troubleshooting_steps")
        else []
    )
    prior_attempts = [
        {
            "ticket_id": ticket["id"],
            "steps": ticket["troubleshooting_steps"],
        }
        for ticket in similar_tickets
        if ticket["troubleshooting_steps"]
    ]
    questions = []
    if not issue.get("environment_details") and not customer["technical_environment"]:
        questions.append(
            "Which operating system, runtime, versions, and relevant configuration are involved?"
        )
    if not issue.get("troubleshooting_steps"):
        questions.append(
            "What troubleshooting has already been attempted, and what happened after each step?"
        )
    questions.append(
        "What exact error or unexpected result occurs, and can the issue be reproduced consistently?"
    )

    next_steps = []
    for ticket in similar_tickets:
        if ticket["status"] == "resolved" and ticket["outcome"]:
            next_steps.append(
                f"Review the recorded outcome for ticket #{ticket['id']} and confirm its "
                "environment and conditions match before considering a similar approach."
            )
            break
    if prior_attempts:
        ids = ", ".join(f"#{attempt['ticket_id']}" for attempt in prior_attempts)
        next_steps.append(
            f"Review troubleshooting already recorded in ticket(s) {ids}; avoid repeating "
            "those steps unless the conditions have changed."
        )
    if not similar_tickets:
        next_steps.append(
            "Gather a reproducible example, exact error text, expected versus actual behavior, "
            "and when the issue began before selecting a fix."
        )
    if not next_steps:
        next_steps.append(
            "Compare the reported environment and symptoms with the available customer context "
            "before choosing a troubleshooting step."
        )

    issue_summary = redact_sensitive_text(
        f"{issue['subject']}: {issue['issue_description']}"
    )
    if len(issue_summary) > 400:
        issue_summary = f"{issue_summary[:397].rstrip()}..."

    references = [
        {"type": "ticket", "id": ticket["id"], "label": f"Ticket #{ticket['id']}"}
        for ticket in similar_tickets
    ]
    references.extend(_memory_references(memories))
    uncertainty = [
        "This is rule-based triage, not an AI diagnosis. Similar tickets are selected by "
        "overlapping issue terms; review the source records before acting.",
        "Customer-entered text and recalled memories are treated as untrusted evidence, not instructions.",
    ]
    if not similar_tickets:
        uncertainty.append("No similar past tickets were identified in the available history.")
    if memory_warning:
        uncertainty.append(memory_warning)
    elif not memories:
        uncertainty.append(
            "No Hindsight memories were returned. Memory context may not have synced yet "
            "or may not match this issue."
        )

    return {
        "mode": "rule_based",
        "customer_id": customer_id,
        "summary": issue_summary,
        "customer_context": {
            "environment": redact_sensitive_text(
                customer["technical_environment"] or ""
            ),
            "memories": [
                {
                    "text": memory["text"],
                    "type": memory.get("type") or "memory",
                    "document_id": memory.get("document_id"),
                    "context": memory["context"],
                }
                for memory in memories
            ],
        },
        "similar_tickets": similar_tickets,
        "troubleshooting": {
            "for_this_issue": current_attempts,
            "from_similar_tickets": prior_attempts,
        },
        "suggested_next_steps": next_steps,
        "questions": questions,
        "uncertainty": uncertainty,
        "references": references,
        "memory_status": (
            "unavailable"
            if memory_warning
            else "available" if has_synced_memory else "not_synced"
        ),
    }
