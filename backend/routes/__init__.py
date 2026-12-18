import re
from datetime import date, datetime

from flask import current_app, jsonify, request, session


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def authenticated_user_id():
    user_id = session.get("user_id")
    if type(user_id) is int and user_id > 0:
        return user_id
    return None


def error_response(message, status):
    return jsonify(error={"message": message}), status


def request_data():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object."
    return data, None


def validate_text_fields(data, required, optional, limits):
    values = {}
    for field in required:
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            return None, f"'{field}' is required and must be a non-empty string."
        value = value.strip()
        if len(value) > limits[field]:
            return None, f"'{field}' must be at most {limits[field]} characters."
        values[field] = value

    for field in optional:
        value = data.get(field)
        if value is None or value == "":
            values[field] = None
            continue
        if not isinstance(value, str):
            return None, f"'{field}' must be a string."
        value = value.strip()
        if len(value) > limits[field]:
            return None, f"'{field}' must be at most {limits[field]} characters."
        values[field] = value or None

    return values, None


def serialize_record(record):
    result = dict(record)
    for field, value in result.items():
        if isinstance(value, (datetime, date)):
            result[field] = value.isoformat()
    return result


def database_error_message(error=None):
    code = getattr(error, "errno", None)
    if code == 1049:
        return (
            f"MySQL database '{current_app.config['MYSQL_DATABASE']}' is missing. "
            "Run 'python -m backend.database.initialize' from the project root."
        )
    if code in {2002, 2003, 2005, 2006, 2013}:
        return (
            "MySQL server is unavailable at the configured host and port. "
            "Check that the server is running and MYSQL_HOST/MYSQL_PORT are correct."
        )
    if code in {1044, 1045, 1142, 1143, 1227}:
        return (
            "MySQL access was denied. Check the configured account credentials and "
            "its privileges for the project database."
        )
    if code == 1146:
        return (
            "A required MySQL table is missing. Run "
            "'python -m backend.database.initialize' from the project root."
        )
    if code == 1054:
        return (
            "The MySQL schema does not match the application. Check the schema "
            "version and initialization output."
        )
    return (
        "A MySQL operation failed. Check the server, configured database, "
        "account permissions, and initialized schema."
    )


def database_error(error=None):
    code = getattr(error, "errno", None)
    current_app.logger.error(
        "Database operation failed (MySQL error code=%s)", code or "unknown"
    )
    return error_response(database_error_message(error), 503)


def valid_email(value):
    return len(value) <= 254 and EMAIL_PATTERN.fullmatch(value) is not None