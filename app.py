import os
from flask import Flask, jsonify, request, session
from dotenv import load_dotenv
from config.db import get_db_connection
from routes.admin import admin_bp
from routes.export import export_bp
from auth_controller import signup, login, logout

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key-change-later")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

app.register_blueprint(admin_bp)
app.register_blueprint(export_bp)


@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "message": "Daily Work Report API is running"}), 200


@app.route("/signup", methods=["POST"])
def signup_route():
    return signup(request.get_json(silent=True) or {})


@app.route("/login", methods=["POST"])
def login_route():
    return login(request.get_json(silent=True) or {})


@app.route("/logout", methods=["POST"])
def logout_route():
    return logout()


@app.route("/customer/reports", methods=["GET"])
def get_customer_reports():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized: please log in"}), 401
    if session.get("role") != "customer":
        return jsonify({"error": "Forbidden: customer access only"}), 403

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                r.id,
                r.user_id,
                u.full_name AS employee_name,
                u.department,
                r.report_date,
                r.status,
                r.blockers,
                r.next_plan,
                COUNT(t.id) AS task_count,
                COALESCE(SUM(t.hours), 0) AS total_hours,
                r.submitted_at
            FROM reports r
            JOIN users u ON r.user_id = u.id
            JOIN customer_employees ce ON ce.employee_id = r.user_id
            LEFT JOIN report_tasks t ON t.report_id = r.id
            WHERE ce.customer_id = %s
              AND r.status = 'approved'
            GROUP BY r.id
            ORDER BY r.report_date DESC
        """, (session["user_id"],))
        reports = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return jsonify({"count": len(reports), "reports": reports}), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)