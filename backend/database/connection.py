import mysql.connector
from flask import current_app


def _connection_options():
    return {
        "host": current_app.config["MYSQL_HOST"],
        "port": current_app.config["MYSQL_PORT"],
        "user": current_app.config["MYSQL_USER"],
        "password": current_app.config["MYSQL_PASSWORD"],
        "charset": "utf8mb4",
        "connection_timeout": 5,
    }


def get_server_connection():
    return mysql.connector.connect(**_connection_options())


def get_connection():
    return mysql.connector.connect(
        **_connection_options(),
        database=current_app.config["MYSQL_DATABASE"],
    )
