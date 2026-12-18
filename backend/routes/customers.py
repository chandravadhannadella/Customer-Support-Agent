import mysql.connector
from flask import Blueprint, current_app, jsonify, request

from backend.database.connection import get_connection
from backend.routes import (
    authenticated_user_id,
    database_error,
    error_response,
    request_data,
    serialize_record,
    valid_email,
    validate_text_fields,
)
from backend.services.customer_memory_service import (
    customer_sync_status,
    recall_memories,
    retry_customer_memory_sync,
)
from backend.services.hindsight_service import HindsightServiceError

customers_bp = Blueprint("customers", __name__)

CUSTOMER_FIELDS = {
    "name": 150,
    "email": 254,
    "company": 200,
    "technical_environment": 10000,
}


@customers_bp.get("")
def list_customers():
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
    try:
        connection = get_connection()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    "SELECT id, name, email, company, technical_environment, "
                    "created_at, updated_at FROM customers "
                    "WHERE owner_user_id = %s ORDER BY name, id",
                    (user_id,),
                )
                customers = [serialize_record(row) for row in cursor.fetchall()]
        finally:
            connection.close()
    except mysql.connector.Error as error:
        return database_error(error)
    return jsonify(customers=customers)


@customers_bp.post("")
def create_customer():
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
    data, error = request_data()
    if error:
        return error_response(error, 400)

    fields, error = validate_text_fields(
        data,
        required=("name", "email"),
        optional=("company", "technical_environment"),
        limits=CUSTOMER_FIELDS,
    )
    if error:
        return error_response(error, 400)
    if not valid_email(fields["email"]):
        return error_response("'email' must be a valid email address.", 400)

    try:
        connection = get_connection()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    "INSERT INTO customers "
                    "(owner_user_id, name, email, company, technical_environment) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (
                        user_id,
                        fields["name"],
                        fields["email"],
                        fields["company"],
                        fields["technical_environment"],
                    ),
                )
                customer_id = cursor.lastrowid
                cursor.execute(
                    "SELECT id, name, email, company, technical_environment, "
                    "created_at, updated_at FROM customers WHERE id = %s",
                    (customer_id,),
                )
                customer = serialize_record(cursor.fetchone())
            connection.commit()
        finally:
            connection.close()
    except mysql.connector.Error as error:
        return database_error(error)

    return jsonify(customer=customer), 201


@customers_bp.get("/<int:customer_id>/memories")
def get_customer_memories(customer_id):
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
    query = request.args.get(
        "query",
        "What technical environment, support history, troubleshooting, and outcomes are recorded?",
    ).strip()
    if not query or len(query) > 1000:
        return error_response("'query' must be between 1 and 1000 characters.", 400)

    try:
        connection = get_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id FROM customers WHERE id = %s AND owner_user_id = %s",
                    (customer_id, user_id),
                )
                if cursor.fetchone() is None:
                    return error_response("Customer not found.", 404)
        finally:
            connection.close()

        sync_status = customer_sync_status(customer_id)
        memories = (
            recall_memories(user_id, customer_id, query)
            if sync_status["synced"] > 0
            else []
        )
    except mysql.connector.Error as error:
        return database_error(error)
    except HindsightServiceError as error:
        current_app.logger.warning(
            "Hindsight recall failed (code=%s, customer_id=%s)",
            error.code,
            customer_id,
        )
        return jsonify(error={"code": error.code, "message": error.public_message}), 503

    return jsonify(
        customer_id=customer_id,
        memories=memories,
        memory_sync=sync_status,
    )


@customers_bp.post("/<int:customer_id>/memories/retry")
def retry_customer_memories(customer_id):
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
    try:
        connection = get_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id FROM customers WHERE id = %s AND owner_user_id = %s",
                    (customer_id, user_id),
                )
                if cursor.fetchone() is None:
                    return error_response("Customer not found.", 404)
        finally:
            connection.close()

        result = retry_customer_memory_sync(customer_id)
    except mysql.connector.Error as error:
        return database_error(error)

    return jsonify(customer_id=customer_id, memory_sync=result)


@customers_bp.get("/<int:customer_id>")
def get_customer(customer_id):
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
    try:
        connection = get_connection()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    "SELECT id, name, email, company, technical_environment, "
                    "created_at, updated_at FROM customers "
                    "WHERE id = %s AND owner_user_id = %s",
                    (customer_id, user_id),
                )
                customer = cursor.fetchone()
        finally:
            connection.close()
    except mysql.connector.Error as error:
        return database_error(error)

    if customer is None:
        return error_response("Customer not found.", 404)
    return jsonify(customer=serialize_record(customer))


@customers_bp.get("/<int:customer_id>/tickets")
def list_customer_tickets(customer_id):
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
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
                    "SELECT t.id, t.customer_id, t.subject, t.issue_description, "
                    "product_or_service, environment_details, "
                    "troubleshooting_steps, resolution, status, priority, "
                    "t.created_at, t.updated_at FROM tickets AS t "
                    "JOIN customers AS c ON c.id = t.customer_id "
                    "WHERE t.customer_id = %s AND c.owner_user_id = %s "
                    "ORDER BY t.created_at DESC, t.id DESC",
                    (customer_id, user_id),
                )
                tickets = [serialize_record(row) for row in cursor.fetchall()]
        finally:
            connection.close()
    except mysql.connector.Error as error:
        return database_error(error)
    return jsonify(tickets=tickets)
