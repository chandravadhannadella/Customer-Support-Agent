from pathlib import Path
import hmac

from flask import Flask, jsonify, redirect, request, send_from_directory, session
import mysql.connector

from backend.config import Config
from backend.database.connection import get_connection
from backend.routes import authenticated_user_id
from backend.routes.auth import auth_bp
from backend.routes.customers import customers_bp
from backend.routes.tickets import tickets_bp
from backend.routes.triage import triage_bp
from backend.routes import database_error_message

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"

app = Flask(
    __name__,
    static_folder=str(FRONTEND_DIR),
    static_url_path="",
)
app.config.from_object(Config)
app.register_blueprint(customers_bp, url_prefix="/api/customers")
app.register_blueprint(tickets_bp, url_prefix="/api/tickets")
app.register_blueprint(triage_bp, url_prefix="/api/triage")
app.register_blueprint(auth_bp, url_prefix="/api/auth")

PUBLIC_API_PATHS = {
    "/api/health",
    "/api/auth/avatars",
    "/api/auth/csrf",
    "/api/auth/login",
    "/api/auth/logout",
    "/api/auth/signup",
}


def _session_secret_ready():
    secret = app.config.get("SECRET_KEY")
    return isinstance(secret, str) and len(secret) >= 32


def _authentication_unavailable():
    return (
        jsonify(
            error={
                "message": (
                    "Account sign-in is unavailable until FLASK_SECRET_KEY is set "
                    "to a random secret of at least 32 characters in .env."
                )
            }
        ),
        503,
    )


@app.before_request
def enforce_authentication_and_csrf():
    if request.path == "/index.html":
        if not _session_secret_ready() or authenticated_user_id() is None:
            return redirect("/login?next=dashboard")

    if request.path.startswith("/api/"):
        if request.path == "/api/health":
            return None
        if request.path != "/api/auth/avatars" and not _session_secret_ready():
            return _authentication_unavailable()
        if request.path not in PUBLIC_API_PATHS and authenticated_user_id() is None:
            return jsonify(error={"message": "Sign in to continue."}), 401
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            expected = session.get("_csrf_token")
            supplied = request.headers.get("X-CSRF-Token")
            if (
                not isinstance(expected, str)
                or not isinstance(supplied, str)
                or not hmac.compare_digest(expected, supplied)
            ):
                return (
                    jsonify(error={"message": "Your session expired. Refresh and try again."}),
                    400,
                )
    return None


@app.get("/")
def index():
    return send_from_directory(FRONTEND_DIR, "landing.html")


@app.get("/dashboard")
def dashboard():
    if not _session_secret_ready():
        return redirect("/login?configuration=missing")
    if authenticated_user_id() is None:
        return redirect("/login?next=dashboard")
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/signup")
def signup_page():
    if _session_secret_ready() and authenticated_user_id() is not None:
        return redirect("/dashboard")
    return send_from_directory(FRONTEND_DIR, "signup.html")


@app.get("/login")
def login_page():
    if _session_secret_ready() and authenticated_user_id() is not None:
        return redirect("/dashboard")
    return send_from_directory(FRONTEND_DIR, "login.html")


@app.get("/api/health")
def health():
    hindsight_configured = bool(
        app.config["HINDSIGHT_API_URL"] and app.config["HINDSIGHT_API_KEY"]
    )
    try:
        connection = get_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        finally:
            connection.close()
    except mysql.connector.Error as error:
        app.logger.error(
            "Health check found MySQL unavailable (error code=%s)",
            getattr(error, "errno", "unknown"),
        )
        return (
            jsonify(
                status="degraded",
                dependencies={
                    "mysql": {
                        "status": "unavailable",
                        "message": database_error_message(error),
                    },
                    "hindsight": {
                        "status": "configured" if hindsight_configured else "not_configured",
                    },
                },
            ),
            503,
        )

    return jsonify(
        status="ok" if hindsight_configured else "degraded",
        dependencies={
            "mysql": {"status": "ok"},
            "hindsight": {
                "status": "configured" if hindsight_configured else "not_configured",
            },
        },
    )


@app.errorhandler(404)
def handle_not_found(error):
    if request.path.startswith("/api/"):
        return jsonify(error={"message": "API resource not found."}), 404
    return error


@app.errorhandler(405)
def handle_method_not_allowed(error):
    if request.path.startswith("/api/"):
        return jsonify(error={"message": "Method not allowed."}), 405
    return error


if __name__ == "__main__":
    app.run(
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=app.config["DEBUG"],
    )