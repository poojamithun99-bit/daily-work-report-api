from werkzeug.security import generate_password_hash, check_password_hash
from config.db import get_db_connection
from flask import jsonify, session


def signup(data):
    username = data.get("username")
    email = data.get("email")
    display_name = data.get("display_name")
    password = data.get("password")

    if not all([username, email, display_name, password]):
        return jsonify({"error": "All fields are required"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT id FROM users WHERE username = %s OR email = %s",
            (username, email)
        )

        if cursor.fetchone():
            return jsonify({"error": "Username or email already exists"}), 409

        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO users
            (username, email, display_name, password_hash, role, status)
            VALUES (%s, %s, %s, %s, 'employee', 'pending')
        """, (username, email, display_name, password_hash))

        conn.commit()

        return jsonify({
            "message": "Signup successful. Waiting for admin approval."
        }), 201

    finally:
        cursor.close()
        conn.close()


def login(data):
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id, username, email, display_name,
                   password_hash, role, status
            FROM users
            WHERE username = %s OR email = %s
        """, (username, username))

        user = cursor.fetchone()

        if not user or not check_password_hash(
            user["password_hash"], password
        ):
            return jsonify({"error": "Invalid login credentials"}), 401

        if user["status"] != "approved":
            return jsonify({
                "error": "Your account is not approved yet"
            }), 403

        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["username"] = user["username"]

        return jsonify({
            "message": "Login successful",
            "user": {
                "id": user["id"],
                "username": user["username"],
                "display_name": user["display_name"],
                "role": user["role"]
            }
        }), 200

    finally:
        cursor.close()
        conn.close()


def logout():
    session.clear()
    return jsonify({"message": "Logout successful"}), 200