import mysql.connector
from flask import Blueprint, current_app, jsonify

from backend.database.connection import get_connection
from backend.routes import (
    authenticated_user_id,
    database_error,
    error_response,
    request_data,
    serialize_record,
    validate_text_fields,
)
from backend.services.customer_memory_service import sync_ticket_memory

tickets_bp = Blueprint("tickets", __name__)

TICKET_FIELDS = {
    "subject": 255,
    "issue_description": 10000,
    "product_or_service": 200,
    "environment_details": 10000,
    "troubleshooting_steps": 10000,
    "resolution": 10000,
}
TICKET_STATUSES = {"open", "in_progress", "resolved"}
TICKET_PRIORITIES = {"low", "medium", "high"}
TICKET_COLUMNS = (
    "id",
    "customer_id",
    "subject",
    "issue_description",
    "product_or_service",
    "environment_details",
    "troubleshooting_steps",
    "resolution",
    "status",
    "priority",
    "created_at",
    "updated_at",
)
TICKET_SELECT = ", ".join(TICKET_COLUMNS)
OWNED_TICKET_SELECT = ", ".join(f"t.{field}" for field in TICKET_COLUMNS)


@tickets_bp.get("/<int:ticket_id>")
def get_ticket(ticket_id):
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
    try:
        connection = get_connection()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    f"SELECT {OWNED_TICKET_SELECT} "
                    "FROM tickets AS t JOIN customers AS c ON c.id = t.customer_id "
                    "WHERE t.id = %s AND c.owner_user_id = %s",
                    (ticket_id, user_id),
                )
                ticket = cursor.fetchone()
        finally:
            connection.close()
    except mysql.connector.Error as error:
        return database_error(error)

    if ticket is None:
        return error_response("Ticket not found.", 404)
    return jsonify(ticket=serialize_record(ticket))


@tickets_bp.post("")
def create_ticket():
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
    data, error = request_data()
    if error:
        return error_response(error, 400)

    customer_id = data.get("customer_id")
    if isinstance(customer_id, bool) or not isinstance(customer_id, int) or customer_id < 1:
        return error_response("'customer_id' must be a positive integer.", 400)

    fields, error = validate_text_fields(
        data,
        required=("subject", "issue_description"),
        optional=(
            "product_or_service",
            "environment_details",
            "troubleshooting_steps",
            "resolution",
        ),
        limits=TICKET_FIELDS,
    )
    if error:
        return error_response(error, 400)

    status = data.get("status", "open")
    priority = data.get("priority", "medium")
    if not isinstance(status, str) or status not in TICKET_STATUSES:
        return error_response(
            "'status' must be one of: open, in_progress, resolved.",
            400,
        )
    if not isinstance(priority, str) or priority not in TICKET_PRIORITIES:
        return error_response("'priority' must be one of: low, medium, high.", 400)

    try:
        connection = get_connection()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    "SELECT id FROM customers WHERE id = %s AND owner_user_id = %s",
                    (customer_id, user_id),
                )
                if cursor.fetchone() is None:
                    return error_response("Customer not found.", 404)
                cursor.execute(
                    "INSERT INTO tickets "
                    "(customer_id, subject, issue_description, product_or_service, "
                    "environment_details, troubleshooting_steps, resolution, "
                    "status, priority) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    (
                        customer_id,
                        fields["subject"],
                        fields["issue_description"],
                        fields["product_or_service"],
                        fields["environment_details"],
                        fields["troubleshooting_steps"],
                        fields["resolution"],
                        status,
                        priority,
                    ),
                )
                ticket_id = cursor.lastrowid
                cursor.execute(
                    f"SELECT {TICKET_SELECT} FROM tickets WHERE id = %s",
                    (ticket_id,),
                )
                ticket = serialize_record(cursor.fetchone())
                cursor.execute(
                    "INSERT INTO ticket_memory_sync (ticket_id, status) "
                    "VALUES (%s, 'pending')",
                    (ticket_id,),
                )
            connection.commit()
        finally:
            connection.close()
    except mysql.connector.Error as error:
        return database_error(error)

    try:
        memory_sync = sync_ticket_memory(ticket_id)
    except mysql.connector.Error as error:
        current_app.logger.error(
            "Ticket memory sync state update failed (MySQL error code=%s, ticket_id=%s)",
            getattr(error, "errno", "unknown"),
            ticket_id,
        )
        memory_sync = {
            "status": "pending",
            "message": "Ticket saved, but memory sync status could not be recorded. Retry it from customer memory.",
        }

    return jsonify(ticket=ticket, memory_sync=memory_sync), 201
