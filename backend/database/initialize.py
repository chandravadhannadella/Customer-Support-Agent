import re
import sys
from pathlib import Path

import mysql.connector
from flask import current_app

from backend.database.connection import get_connection, get_server_connection

REQUIRED_TABLES = ("users", "customers", "tickets", "ticket_memory_sync")
DATABASE_NAME_PATTERN = re.compile(r"[A-Za-z0-9_]{1,64}\Z")


def _database_identifier():
    database_name = current_app.config["MYSQL_DATABASE"]
    if not isinstance(database_name, str) or not DATABASE_NAME_PATTERN.fullmatch(
        database_name
    ):
        raise ValueError(
            "MYSQL_DATABASE must contain 1 to 64 ASCII letters, digits, or underscores."
        )
    return f"`{database_name.replace('`', '``')}`"


def _ensure_customer_owner_schema(connection):
    database_name = current_app.config["MYSQL_DATABASE"]
    changes = {"column_added": False, "index_added": False, "foreign_key_added": False}
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT COLUMN_TYPE, IS_NULLABLE FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'customers' "
            "AND COLUMN_NAME = 'owner_user_id'",
            (database_name,),
        )
        owner_column = cursor.fetchone()
        if owner_column is None:
            cursor.execute(
                "ALTER TABLE customers ADD COLUMN owner_user_id "
                "BIGINT UNSIGNED NULL"
            )
            changes["column_added"] = True
        elif owner_column[0].lower() != "bigint unsigned" or owner_column[1] != "YES":
            raise RuntimeError(
                "customers.owner_user_id exists with an incompatible definition; "
                "no account migration was applied."
            )

        cursor.execute(
            "SELECT INDEX_NAME FROM INFORMATION_SCHEMA.STATISTICS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'customers' "
            "AND INDEX_NAME = 'idx_customers_owner_user_id'",
            (database_name,),
        )
        if cursor.fetchone() is None:
            cursor.execute(
                "ALTER TABLE customers ADD INDEX idx_customers_owner_user_id "
                "(owner_user_id)"
            )
            changes["index_added"] = True

        cursor.execute(
            "SELECT CONSTRAINT_NAME FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'customers' "
            "AND COLUMN_NAME = 'owner_user_id' "
            "AND REFERENCED_TABLE_NAME = 'users' "
            "AND REFERENCED_COLUMN_NAME = 'id'",
            (database_name,),
        )
        if cursor.fetchone() is None:
            cursor.execute(
                "ALTER TABLE customers ADD CONSTRAINT fk_customers_owner_user "
                "FOREIGN KEY (owner_user_id) REFERENCES users (id) "
                "ON UPDATE CASCADE ON DELETE RESTRICT"
            )
            changes["foreign_key_added"] = True
    return changes


def initialize_schema():
    database_name = current_app.config["MYSQL_DATABASE"]
    quoted_database = _database_identifier()
    schema_path = Path(__file__).with_name("schema.sql")
    statements = [
        statement.strip()
        for statement in schema_path.read_text(encoding="utf-8").split(";")
        if statement.strip()
    ]

    server_connection = get_server_connection()
    try:
        with server_connection.cursor() as cursor:
            cursor.execute(
                "SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA "
                "WHERE SCHEMA_NAME = %s",
                (database_name,),
            )
            database_existed = cursor.fetchone() is not None
            if not database_existed:
                cursor.execute(
                    f"CREATE DATABASE IF NOT EXISTS {quoted_database} "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
    finally:
        server_connection.close()

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            placeholders = ", ".join(["%s"] * len(REQUIRED_TABLES))
            cursor.execute(
                "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
                f"WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE' "
                f"AND TABLE_NAME IN ({placeholders})",
                (database_name, *REQUIRED_TABLES),
            )
            existing_tables = {row[0] for row in cursor.fetchall()}
            for statement in statements:
                cursor.execute(statement)
        ownership_changes = _ensure_customer_owner_schema(connection)
        connection.commit()

        with connection.cursor() as cursor:
            placeholders = ", ".join(["%s"] * len(REQUIRED_TABLES))
            cursor.execute(
                "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
                f"WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE' "
                f"AND TABLE_NAME IN ({placeholders})",
                (database_name, *REQUIRED_TABLES),
            )
            ready_tables = {row[0] for row in cursor.fetchall()}
        missing_tables = set(REQUIRED_TABLES) - ready_tables
        if missing_tables:
            raise RuntimeError(
                "Schema initialization did not create all required tables."
            )
    finally:
        connection.close()

    return {
        "database_created": not database_existed,
        "tables_created": tuple(
            table for table in REQUIRED_TABLES if table not in existing_tables
        ),
        "tables_existing": tuple(
            table for table in REQUIRED_TABLES if table in existing_tables
        ),
        "ownership_changes": ownership_changes,
    }


def _safe_mysql_error(error):
    code = getattr(error, "errno", None)
    if code == 1044:
        return (
            "MySQL error 1044: access denied while creating or using the configured "
            "database. Ask a MySQL administrator to create only the configured "
            "database and grant the configured account access to it."
        )
    if code == 1045:
        return (
            "MySQL error 1045: access denied for the configured account. Verify "
            "MYSQL_USER, MYSQL_PASSWORD, and the account's host permissions."
        )
    if code in {1142, 1143, 1227}:
        return (
            f"MySQL error {code}: the configured account lacks a required privilege. "
            "If this occurred while creating the schema, ask an administrator to "
            "create only the configured database; otherwise grant the required "
            "table privileges on that database only."
        )
    if code in {2002, 2003, 2005, 2006, 2013}:
        return (
            f"MySQL error {code}: the server at the configured host and port is "
            "unavailable or the connection was interrupted."
        )
    if code == 1049:
        return (
            "MySQL error 1049: the configured database is missing or became "
            "unavailable during initialization."
        )
    return (
        f"MySQL initialization failed (error {code or 'unknown'}). "
        "Sensitive connection details were withheld."
    )


if __name__ == "__main__":
    from backend.app import app

    try:
        with app.app_context():
            result = initialize_schema()
    except mysql.connector.Error as error:
        print(_safe_mysql_error(error), file=sys.stderr)
        raise SystemExit(1) from None
    except (RuntimeError, ValueError) as error:
        print(f"Schema initialization failed: {error}", file=sys.stderr)
        raise SystemExit(1) from None

    database = app.config["MYSQL_DATABASE"]
    if result["database_created"]:
        print(f"Created configured database: {database}")
    else:
        print(f"Configured database already existed: {database}")
    if result["tables_created"]:
        print(f"Created required tables: {', '.join(result['tables_created'])}")
    else:
        print("All required tables already existed.")
    if result["tables_existing"]:
        print(
            "Preserved existing tables and rows: "
            f"{', '.join(result['tables_existing'])}"
        )
    ownership_changes = result["ownership_changes"]
    if ownership_changes["column_added"]:
        print("Added nullable customers.owner_user_id; existing customers remain unassigned.")
    if ownership_changes["index_added"] or ownership_changes["foreign_key_added"]:
        print("Added customer ownership index and foreign key.")
    print("Schema initialization completed; existing data was not deleted.")
