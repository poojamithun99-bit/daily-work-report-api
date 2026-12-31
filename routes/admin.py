from flask import Blueprint, jsonify, request
from config.db import get_db_connection
from auth_middleware import require_admin

admin_bp = Blueprint("admin", __name__)


# GET /admin/pending-users
@admin_bp.route("/admin/pending-users", methods=["GET"])
def get_pending_users():
    auth_error = require_admin()
    if auth_error:
        return auth_error

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT id, username, email, display_name, role, status, created_at
            FROM users
            WHERE status = 'pending'
            ORDER BY created_at ASC
        """)
        users = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return jsonify({"count": len(users), "users": users}), 200


# PATCH /admin/users/<id>
@admin_bp.route("/admin/users/<int:user_id>", methods=["PATCH"])
def update_user_status(user_id):
    auth_error = require_admin()
    if auth_error:
        return auth_error

    data = request.get_json(silent=True) or {}
    status = data.get("status", "")

    if status not in ("approved", "rejected"):
        return jsonify({
            "error": "Status must be 'approved' or 'rejected'"
        }), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id FROM users WHERE id = %s",
            (user_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "User not found"}), 404

        cursor.execute(
            "UPDATE users SET status = %s WHERE id = %s",
            (status, user_id)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    return jsonify({
        "message": f"User {status} successfully",
        "id": user_id,
        "status": status
    }), 200


# GET /admin/reports?user_id=&date=&search=
@admin_bp.route("/admin/reports", methods=["GET"])
def get_all_reports():
    auth_error = require_admin()
    if auth_error:
        return auth_error

    sql = """
        SELECT
            r.id,
            r.user_id,
            u.display_name AS employee_name,
            u.email AS employee_email,
            r.work_date,
            r.description,
            COUNT(f.id) AS attachment_count,
            r.created_at
        FROM work_reports r
        JOIN users u ON r.user_id = u.id
        LEFT JOIN work_report_files f ON f.work_report_id = r.id
        WHERE 1=1
    """

    params = []

    user_id = request.args.get("user_id")
    if user_id:
        if not user_id.isdigit():
            return jsonify({"error": "Invalid user_id; must be a positive integer"}), 400
        sql += " AND r.user_id = %s"
        params.append(int(user_id))

    date = request.args.get("date")
    if date:
        sql += " AND r.work_date = %s"
        params.append(date)

    search = request.args.get("search")
    if search:
        sql += """
            AND (
                r.description LIKE %s
                OR u.display_name LIKE %s
                OR u.username LIKE %s
            )
        """
        term = f"%{search}%"
        params.extend([term, term, term])

    sql += " GROUP BY r.id ORDER BY r.work_date DESC, r.created_at DESC"

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, tuple(params))
        reports = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return jsonify({
        "count": len(reports),
        "reports": reports
    }), 200