import re

from flask import current_app

from backend.database.connection import get_connection
from backend.services.hindsight_service import (
    HindsightServiceError,
    recall_customer_memories,
    retain_ticket_memory,
)

SENSITIVE_LINE = re.compile(
    r"\b(?:password|passwd|passphrase|pwd|api[_ -]?key|access[_ -]?token|"
    r"refresh[_ -]?token|auth(?:orization)?[_ -]?token|client[_ -]?secret|"
    r"secret[_ -]?key|credential|private[_ -]?key)\b\s*(?::|=|\bis\b)\s*.+",
    re.IGNORECASE,
)
PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----.*?"
    r"-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    re.IGNORECASE | re.DOTALL,
)
SECRET_PATTERNS = (
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*"), "Bearer [REDACTED]"),
    (re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"), "[REDACTED AWS KEY]"),
    (re.compile(r"\b(?:gh[pousr])_[A-Za-z0-9]{20,}\b"), "[REDACTED TOKEN]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "[REDACTED TOKEN]"),
    (
        re.compile(r"\b(?:sk-|sk_(?:live|test)_)[A-Za-z0-9_-]{20,}\b"),
        "[REDACTED API KEY]",
    ),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "[REDACTED API KEY]"),
    (re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b"), "[REDACTED TOKEN]"),
    (re.compile(r"\b(?:gsk_|hsk_|hf_|r8_|pplx-)[A-Za-z0-9_-]{16,}\b"), "[REDACTED TOKEN]"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), "[REDACTED TOKEN]"),
    (
        re.compile(r"\b(?:mysql|postgres(?:ql)?|mongodb(?:\+srv)?)://[^/\s:@]+:[^/\s@]+@"),
        "[REDACTED DATABASE CREDENTIALS]",
    ),
    (
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
        "[REDACTED TOKEN]",
    ),
    (
        re.compile(r"\b(https?://)[^/\s:@]+:[^/\s@]+@"),
        r"\1[REDACTED]@",
    ),
)
REDACTED_LINE = "[REDACTED: possible authentication secret]"


def redact_sensitive_text(value):
    text = PRIVATE_KEY_BLOCK.sub("[REDACTED PRIVATE KEY]", str(value))
    lines = []
    for line in text.splitlines():
        if SENSITIVE_LINE.search(line):
            lines.append(REDACTED_LINE)
            continue
        for pattern, replacement in SECRET_PATTERNS:
            line = pattern.sub(replacement, line)
        lines.append(line)
    return "\n".join(lines)


def _memory_content(ticket):
    lines = [
        f"Support ticket #{ticket['id']} for application customer ID {ticket['customer_id']}.",
        f"Ticket status recorded by support: {ticket['status']}.",
        f"Priority recorded by support: {ticket['priority']}.",
        "The following details are reported or agent-entered notes, not independently verified.",
    ]
    fields = (
        ("Subject reported", ticket["subject"]),
        ("Issue and symptoms reported", ticket["issue_description"]),
        ("Customer technical environment recorded in profile", ticket["technical_environment"]),
        ("Environment details recorded for this ticket", ticket["environment_details"]),
        ("Troubleshooting steps recorded as attempted", ticket["troubleshooting_steps"]),
    )
    for label, value in fields:
        if value:
            lines.append(f"{label}: {redact_sensitive_text(value)}")

    if ticket["product_or_service"]:
        lines.append(f"Product or service recorded: {redact_sensitive_text(ticket['product_or_service'])}")
    if ticket["resolution"]:
        lines.append(
            "Outcome note entered by support (the stated result is not independently verified): "
            f"{redact_sensitive_text(ticket['resolution'])}"
        )
    elif ticket["status"] == "resolved":
        lines.append("Ticket is marked resolved, but no resolution details were recorded.")
    else:
        lines.append("Outcome is unconfirmed; no resolution details were recorded.")
    return "\n".join(lines)


def _update_sync_status(ticket_id, status, error_code=None, synced=False):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE ticket_memory_sync SET status = %s, last_error_code = %s, "
                "last_synced_at = CASE WHEN %s THEN CURRENT_TIMESTAMP ELSE last_synced_at END "
                "WHERE ticket_id = %s",
                (status, error_code, synced, ticket_id),
            )
        connection.commit()
    finally:
        connection.close()


def sync_ticket_memory(ticket_id):
    connection = get_connection()
    try:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT t.id, t.customer_id, c.owner_user_id, t.subject, t.issue_description, "
                "t.product_or_service, t.environment_details, t.troubleshooting_steps, "
                "t.resolution, t.status, t.priority, c.technical_environment "
                "FROM tickets AS t JOIN customers AS c ON c.id = t.customer_id "
                "WHERE t.id = %s",
                (ticket_id,),
            )
            ticket = cursor.fetchone()
            if ticket is None:
                return {"status": "not_found"}
            if ticket["owner_user_id"] is None:
                return {"status": "owner_unassigned"}

            cursor.execute(
                "INSERT INTO ticket_memory_sync (ticket_id, status, attempts) "
                "VALUES (%s, 'pending', 1) "
                "ON DUPLICATE KEY UPDATE status = 'pending', attempts = attempts + 1, "
                "last_error_code = NULL",
                (ticket_id,),
            )
        connection.commit()
    finally:
        connection.close()

    try:
        retain_ticket_memory(
            account_id=ticket["owner_user_id"],
            customer_id=ticket["customer_id"],
            ticket_id=ticket_id,
            content=_memory_content(ticket),
        )
    except HindsightServiceError as error:
        current_app.logger.warning(
            "Ticket memory sync failed (ticket_id=%s, code=%s)",
            ticket_id,
            error.code,
        )
        _update_sync_status(ticket_id, "failed", error.code)
        return {
            "status": "failed",
            "error_code": error.code,
            "message": error.public_message,
        }

    _update_sync_status(ticket_id, "synced", synced=True)
    return {"status": "synced"}


def customer_sync_status(customer_id):
    connection = get_connection()
    try:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT s.status, COUNT(*) AS count "
                "FROM ticket_memory_sync AS s "
                "JOIN tickets AS t ON t.id = s.ticket_id "
                "WHERE t.customer_id = %s GROUP BY s.status",
                (customer_id,),
            )
            rows = cursor.fetchall()
    finally:
        connection.close()

    summary = {"pending": 0, "failed": 0, "synced": 0}
    for row in rows:
        summary[row["status"]] = row["count"]
    return summary


def retry_customer_memory_sync(customer_id):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT s.ticket_id FROM ticket_memory_sync AS s "
                "JOIN tickets AS t ON t.id = s.ticket_id "
                "WHERE t.customer_id = %s AND s.status IN ('pending', 'failed') "
                "ORDER BY s.ticket_id",
                (customer_id,),
            )
            ticket_ids = [row[0] for row in cursor.fetchall()]
    finally:
        connection.close()

    results = [
        {"ticket_id": ticket_id, **sync_ticket_memory(ticket_id)}
        for ticket_id in ticket_ids
    ]
    return {
        "attempted": len(results),
        "synced": sum(result["status"] == "synced" for result in results),
        "failed": sum(result["status"] == "failed" for result in results),
        "results": results,
    }


def recall_memories(account_id, customer_id, query):
    return recall_customer_memories(
        account_id=account_id,
        customer_id=customer_id,
        query=redact_sensitive_text(query),
    )
