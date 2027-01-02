from werkzeug.security import generate_password_hash, check_password_hash
from config.db import get_db_connection
from flask import jsonify, session


def signup(data):
    full_name = data.get("full_name")
    email = data.get("email")
    password = data.get("password")
    department = data.get("department")
    job_title = data.get("job_title")

    if not all([full_name, email, password]):
        return jsonify({"error": "full_name, email, and password are required"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({"error": "Email already exists"}), 409

        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO users
            (full_name, email, password_hash, role, department, job_title, is_active, failed_logins)
            VALUES (%s, %s, %s, 'employee', %s, %s, 0, 0)
        """, (full_name, email, password_hash, department, job_title))

        conn.commit()

        return jsonify({
            "message": "Signup successful. Waiting for admin approval."
        }), 201

    finally:
        cursor.close()
        conn.close()


def login(data):
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id, full_name, email, password_hash, role, department, job_title, is_active
            FROM users
            WHERE email = %s
        """, (email,))

        user = cursor.fetchone()

        if not user or not check_password_hash(user["password_hash"], password):
            return jsonify({"error": "Invalid login credentials"}), 401

        if not user["is_active"]:
            return jsonify({
                "error": "Your account is not approved/active yet"
            }), 403

        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["email"] = user["email"]

        return jsonify({
            "message": "Login successful",
            "user": {
                "id": user["id"],
                "full_name": user["full_name"],
                "email": user["email"],
                "role": user["role"],
                "department": user["department"],
                "job_title": user["job_title"]
            }
        }), 200

    finally:
        cursor.close()
        conn.close()


def logout():
    session.clear()
    return jsonify({"message": "Logout successful"}), 200