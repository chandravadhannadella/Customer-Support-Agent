import mysql.connector
from flask import Blueprint, current_app, jsonify

from backend.routes import (
    authenticated_user_id,
    database_error,
    error_response,
    request_data,
    validate_text_fields,
)
from backend.services.triage_service import build_rule_based_triage

triage_bp = Blueprint("triage", __name__)

TRIAGE_FIELDS = {
    "subject": 255,
    "issue_description": 10000,
    "product_or_service": 200,
    "environment_details": 10000,
    "troubleshooting_steps": 10000,
}


@triage_bp.post("")
def triage_issue():
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
    data, error = request_data()
    if error:
        return error_response(error, 400)

    customer_id = data.get("customer_id")
    if (
        isinstance(customer_id, bool)
        or not isinstance(customer_id, int)
        or customer_id < 1
    ):
        return error_response("'customer_id' must be a positive integer.", 400)

    issue, error = validate_text_fields(
        data,
        required=("subject", "issue_description"),
        optional=(
            "product_or_service",
            "environment_details",
            "troubleshooting_steps",
        ),
        limits=TRIAGE_FIELDS,
    )
    if error:
        return error_response(error, 400)

    try:
        triage = build_rule_based_triage(user_id, customer_id, issue)
    except mysql.connector.Error as error:
        return database_error(error)

    if triage is None:
        return error_response("Customer not found.", 404)

    current_app.logger.info(
        "Rule-based triage generated (customer_id=%s)", customer_id
    )
    return jsonify(triage=triage, ticket_created=False)
