import secrets
from pathlib import Path
from urllib.parse import quote

import mysql.connector
from flask import Blueprint, current_app, jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash

from backend.database.connection import get_connection
from backend.routes import (
    authenticated_user_id,
    database_error,
    error_response,
    request_data,
    valid_email,
)

auth_bp = Blueprint("auth", __name__)
AVATAR_DIRECTORY = (
    Path(__file__).resolve().parents[2] / "frontend" / "assets" / "profile-icons"
)
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128


def available_avatars():
    if not AVATAR_DIRECTORY.is_dir():
        return []
    return sorted(
        (
            path.name
            for path in AVATAR_DIRECTORY.iterdir()
            if path.is_file() and path.suffix.lower() == ".png"
        ),
        key=str.casefold,
    )


def _avatar_url(filename):
    if filename not in available_avatars():
        return None
    return f"/assets/profile-icons/{quote(filename, safe='')}"


def _user_payload(user):
    return {
        "id": user["id"],
        "email": user["email"],
        "avatar_filename": user["avatar_filename"],
        "avatar_url": _avatar_url(user["avatar_filename"]),
    }


def _start_user_session(user_id):
    session.clear()
    session["_csrf_token"] = secrets.token_urlsafe(32)
    session["user_id"] = user_id


@auth_bp.get("/csrf")
def csrf_token():
    token = session.get("_csrf_token")
    if not isinstance(token, str):
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return jsonify(csrf_token=token)


@auth_bp.get("/avatars")
def list_avatars():
    return jsonify(
        avatars=[
            {"filename": filename, "url": _avatar_url(filename)}
            for filename in available_avatars()
        ]
    )


@auth_bp.post("/signup")
def signup():
    data, error = request_data()
    if error:
        return error_response(error, 400)

    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not valid_email(email.strip()):
        return error_response("Enter a valid email address.", 400)
    email = email.strip().lower()
    if (
        not isinstance(password, str)
        or not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH
    ):
        return error_response(
            f"Password must be between {MIN_PASSWORD_LENGTH} and "
            f"{MAX_PASSWORD_LENGTH} characters.",
            400,
        )

    avatar_filename = data.get("avatar_filename")
    avatars = available_avatars()
    if avatars and (
        not isinstance(avatar_filename, str) or avatar_filename not in avatars
    ):
        return error_response("Choose an available profile avatar.", 400)
    if not avatars and avatar_filename not in (None, ""):
        return error_response("No profile avatars are currently available.", 400)
    if not avatars:
        avatar_filename = None

    try:
        connection = get_connection()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    "INSERT INTO users (email, password_hash, avatar_filename) "
                    "VALUES (%s, %s, %s)",
                    (
                        email,
                        generate_password_hash(password, method="scrypt"),
                        avatar_filename,
                    ),
                )
                user_id = cursor.lastrowid
                cursor.execute(
                    "SELECT id, email, avatar_filename FROM users WHERE id = %s",
                    (user_id,),
                )
                user = cursor.fetchone()
            connection.commit()
        finally:
            connection.close()
    except mysql.connector.Error as error:
        if getattr(error, "errno", None) == 1062:
            return error_response("An account with that email already exists.", 409)
        return database_error(error)

    _start_user_session(user["id"])
    current_app.logger.info("Account created (user_id=%s)", user["id"])
    return jsonify(user=_user_payload(user)), 201


@auth_bp.post("/login")
def login():
    data, error = request_data()
    if error:
        return error_response(error, 400)

    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not valid_email(email.strip()):
        return error_response("Enter a valid email address.", 400)
    if not isinstance(password, str) or not 1 <= len(password) <= MAX_PASSWORD_LENGTH:
        return error_response("Email or password is incorrect.", 401)

    try:
        connection = get_connection()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    "SELECT id, email, password_hash, avatar_filename "
                    "FROM users WHERE email = %s",
                    (email.strip().lower(),),
                )
                user = cursor.fetchone()
        finally:
            connection.close()
    except mysql.connector.Error as error:
        return database_error(error)

    if user is None or not check_password_hash(user["password_hash"], password):
        return error_response("Email or password is incorrect.", 401)

    _start_user_session(user["id"])
    current_app.logger.info("Account signed in (user_id=%s)", user["id"])
    return jsonify(user=_user_payload(user))


@auth_bp.post("/logout")
def logout():
    session.clear()
    return jsonify(logged_out=True)


@auth_bp.get("/me")
def current_user():
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
    try:
        connection = get_connection()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    "SELECT id, email, avatar_filename FROM users WHERE id = %s",
                    (user_id,),
                )
                user = cursor.fetchone()
        finally:
            connection.close()
    except mysql.connector.Error as error:
        return database_error(error)
    if user is None:
        session.clear()
        return error_response("Sign in to continue.", 401)
    return jsonify(user=_user_payload(user))


@auth_bp.patch("/avatar")
def update_avatar():
    user_id = authenticated_user_id()
    if user_id is None:
        return error_response("Sign in to continue.", 401)
    data, error = request_data()
    if error:
        return error_response(error, 400)
    filename = data.get("avatar_filename")
    if not isinstance(filename, str) or filename not in available_avatars():
        return error_response("Choose an available profile avatar.", 400)

    try:
        connection = get_connection()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    "UPDATE users SET avatar_filename = %s WHERE id = %s",
                    (filename, user_id),
                )
                cursor.execute(
                    "SELECT id, email, avatar_filename FROM users WHERE id = %s",
                    (user_id,),
                )
                user = cursor.fetchone()
            connection.commit()
        finally:
            connection.close()
    except mysql.connector.Error as error:
        return database_error(error)
    if user is None:
        session.clear()
        return error_response("Sign in to continue.", 401)
    return jsonify(user=_user_payload(user))
