import hashlib
import os
import re
import secrets
import sqlite3
import time

from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import (
    VerificationError,
    VerifyMismatchError,
)


BASE_DIR = Path(__file__).resolve().parent

DATABASE_PATH = Path(
    os.getenv(
        "PHOENIX_AUTH_DB",
        str(BASE_DIR / "data" / "phoenix-auth.db"),
    )
)

SESSION_TTL_SECONDS = 60 * 60 * 8

password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
)


def get_connection():
    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=10,
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at INTEGER NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_sessions_token_hash
            ON sessions(token_hash)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_sessions_expires_at
            ON sessions(expires_at)
        """)


def validate_username(username):
    if not isinstance(username, str):
        raise ValueError("Invalid username.")

    username = username.strip()

    if not re.fullmatch(
        r"[A-Za-z0-9_.-]{3,64}",
        username,
    ):
        raise ValueError(
            "Username must contain 3-64 letters, "
            "numbers, dots, underscores or hyphens."
        )

    return username


def hash_password(password):
    if not isinstance(password, str):
        raise ValueError("Invalid password.")

    if len(password) < 12 or len(password) > 1024:
        raise ValueError(
            "Password must contain between 12 and 1024 characters."
        )

    return password_hasher.hash(password)


def verify_password(password, stored_hash):
    if not isinstance(password, str):
        return False

    if not isinstance(stored_hash, str):
        return False

    try:
        return password_hasher.verify(
            stored_hash,
            password,
        )

    except (VerifyMismatchError, VerificationError):
        return False


def create_user(username, password):
    username = validate_username(username)
    stored_hash = hash_password(password)

    now = int(time.time())

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO users (
                username,
                password_hash,
                created_at
            )
            VALUES (?, ?, ?)
            """,
            (username, stored_hash, now),
        )

        return cursor.lastrowid


def authenticate_user(username, password):
    if not isinstance(username, str):
        return None

    if not isinstance(password, str):
        return None

    with get_connection() as connection:
        user = connection.execute(
            """
            SELECT id, username, password_hash, is_active
            FROM users
            WHERE username = ?
            """,
            (username.strip(),),
        ).fetchone()

    if user is None or not user["is_active"]:
        return None

    if not verify_password(
        password,
        user["password_hash"],
    ):
        return None

    return {
        "id": user["id"],
        "username": user["username"],
    }


def create_session(user_id):
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    now = int(time.time())
    expires_at = now + SESSION_TTL_SECONDS

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO sessions (
                user_id,
                token_hash,
                created_at,
                expires_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                user_id,
                token_hash,
                now,
                expires_at,
            ),
        )

    return raw_token


def get_session_user(raw_token):
    if not isinstance(raw_token, str) or not raw_token:
        return None

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    now = int(time.time())

    with get_connection() as connection:
        user = connection.execute(
            """
            SELECT
                users.id,
                users.username
            FROM sessions
            JOIN users
                ON users.id = sessions.user_id
            WHERE sessions.token_hash = ?
              AND sessions.expires_at > ?
              AND users.is_active = 1
            """,
            (token_hash, now),
        ).fetchone()

    if user is None:
        return None

    return {
        "id": user["id"],
        "username": user["username"],
    }


def revoke_session(raw_token):
    if not isinstance(raw_token, str) or not raw_token:
        return

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM sessions
            WHERE token_hash = ?
            """,
            (token_hash,),
        )


def cleanup_expired_sessions():
    now = int(time.time())

    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM sessions
            WHERE expires_at <= ?
            """,
            (now,),
        )

        return cursor.rowcount
