

import sqlite3
import secrets
import hashlib
import hmac
import json

from pathlib import Path
from datetime import datetime, timedelta


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "twiggy_users.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                city TEXT NOT NULL,
                diet TEXT NOT NULL,
                allergens TEXT NOT NULL,
                budget REAL NOT NULL,
                address TEXT NOT NULL DEFAULT '',
                latitude REAL,
                longitude REAL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS tokens (
                token TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                expires_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        user_columns = connection.execute(
            "PRAGMA table_info(users)"
        ).fetchall()

        column_names = [column["name"] for column in user_columns]

        if "address" not in column_names:
            connection.execute(
                "ALTER TABLE users ADD COLUMN address TEXT NOT NULL DEFAULT ''"
            )

        if "latitude" not in column_names:
            connection.execute(
                "ALTER TABLE users ADD COLUMN latitude REAL"
            )

        if "longitude" not in column_names:
            connection.execute(
                "ALTER TABLE users ADD COLUMN longitude REAL"
            )

        token_columns = connection.execute(
            "PRAGMA table_info(tokens)"
        ).fetchall()

        token_column_names = [column["name"] for column in token_columns]

        if "expires_at" not in token_column_names:
            connection.execute(
                "ALTER TABLE tokens ADD COLUMN expires_at TEXT"
            )


initialize_database()


def hash_password(password):
    salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()

    return salt + ":" + hashed


def verify_password(password, stored_password):
    salt, stored_hash = stored_password.split(":")

    new_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()

    return hmac.compare_digest(new_hash, stored_hash)


def create_token(user_id):
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now() + timedelta(hours=24)

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO tokens (token, user_id, expires_at)
            VALUES (?, ?, ?)
            """,
            (token, user_id, expires_at.isoformat())
        )

    return token


def signup(
    username,
    password,
    city,
    diet="veg",
    allergens=None,
    budget=500,
    address="",
    latitude=None,
    longitude=None
):
    if not username.strip():
        raise ValueError("Username is required")

    if len(password) < 6:
        raise ValueError("Password must contain at least 6 characters")

    if diet not in ["veg", "nonveg", "jain", "eggetarian"]:
        raise ValueError("Invalid diet preference")

    if budget <= 0:
        raise ValueError("Budget must be greater than zero")

    if latitude is not None and not -90 <= latitude <= 90:
        raise ValueError("Invalid latitude")

    if longitude is not None and not -180 <= longitude <= 180:
        raise ValueError("Invalid longitude")

    user_id = "USER-" + secrets.token_hex(4).upper()
    password_hash = hash_password(password)

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO users
                (
                    user_id, username, password, city,
                    diet, allergens, budget, address,
                    latitude, longitude
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    username,
                    password_hash,
                    city,
                    diet,
                    json.dumps(allergens or []),
                    budget,
                    address,
                    latitude,
                    longitude
                )
            )

    except sqlite3.IntegrityError:
        raise ValueError("Username already exists")

    token = create_token(user_id)

    return {
        "message": "Signup successful",
        "user_id": user_id,
        "token": token,
        "profile": get_user_profile(user_id)
    }


def login(username, password):
    with get_connection() as connection:
        user = connection.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()

    if user is None:
        raise ValueError("User not found")

    if not verify_password(password, user["password"]):
        raise ValueError("Incorrect password")

    token = create_token(user["user_id"])

    return {
        "message": "Login successful",
        "user_id": user["user_id"],
        "token": token
    }


def get_user_from_token(token):
    with get_connection() as connection:
        record = connection.execute(
            "SELECT * FROM tokens WHERE token = ?",
            (token,)
        ).fetchone()

    if record is None:
        raise ValueError("Invalid or expired token")

    if not record["expires_at"]:
        raise ValueError("Token expiry information missing")

    expires_at = datetime.fromisoformat(record["expires_at"])

    if datetime.now() > expires_at:
        raise ValueError("Token has expired")

    return record["user_id"]


def get_user_profile(user_id):
    with get_connection() as connection:
        user = connection.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()

    if user is None:
        raise ValueError("User not found")

    return {
        "city": user["city"],
        "diet": user["diet"],
        "allergens": json.loads(user["allergens"]),
        "budget": user["budget"],
        "address": user["address"],
        "latitude": user["latitude"],
        "longitude": user["longitude"]
    }
def update_delivery_address(
    user_id,
    address,
    latitude,
    longitude
):
    if not address.strip():
        raise ValueError("Delivery address is required")

    if not -90 <= latitude <= 90:
        raise ValueError("Invalid latitude")

    if not -180 <= longitude <= 180:
        raise ValueError("Invalid longitude")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE users
            SET address = ?, latitude = ?, longitude = ?
            WHERE user_id = ?
            """,
            (address, latitude, longitude, user_id)
        )

        if cursor.rowcount == 0:
            raise ValueError("User not found")

    return {
        "message": "Delivery address updated successfully",
        "profile": get_user_profile(user_id)
    }
def update_diet_preference(user_id, diet):
    allowed_diets = ["veg", "nonveg", "jain", "eggetarian"]

    if diet not in allowed_diets:
        raise ValueError("Invalid diet preference")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE users
            SET diet = ?
            WHERE user_id = ?
            """,
            (diet, user_id)
        )

        if cursor.rowcount == 0:
            raise ValueError("User not found")

    return {
        "message": "Diet preference updated successfully",
        "profile": get_user_profile(user_id)
    }