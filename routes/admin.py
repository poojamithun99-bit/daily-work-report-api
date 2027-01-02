from flask import Blueprint, jsonify, request, session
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
            SELECT id, full_name, email, role, department, job_title, is_active, created_at
            FROM users
            WHERE is_active = 0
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

    is_active = 1 if status == "approved" else 0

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
            "UPDATE users SET is_active = %s WHERE id = %s",
            (is_active, user_id)
        )

        # Record action in audit_log
        cursor.execute("""
            INSERT INTO audit_log (user_id, action, target_id)
            VALUES (%s, %s, %s)
        """, (session.get("user_id"), f"user_{status}", user_id))

        conn.commit()
    finally:
        cursor.close()
        conn.close()

    return jsonify({
        "message": f"User {status} successfully",
        "id": user_id,
        "status": status,
        "is_active": is_active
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
            u.full_name AS employee_name,
            u.email AS employee_email,
            u.department,
            r.report_date,
            r.status,
            r.blockers,
            r.next_plan,
            r.admin_remark,
            COUNT(t.id) AS task_count,
            COALESCE(SUM(t.hours), 0) AS total_hours,
            r.submitted_at,
            r.reviewed_by,
            r.reviewed_at
        FROM reports r
        JOIN users u ON r.user_id = u.id
        LEFT JOIN report_tasks t ON t.report_id = r.id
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
        sql += " AND r.report_date = %s"
        params.append(date)

    search = request.args.get("search")
    if search:
        sql += """
            AND (
                u.full_name LIKE %s
                OR u.email LIKE %s
                OR r.blockers LIKE %s
                OR r.next_plan LIKE %s
                OR t.title LIKE %s
                OR t.description LIKE %s
            )
        """
        term = f"%{search}%"
        params.extend([term, term, term, term, term, term])

    sql += " GROUP BY r.id ORDER BY r.report_date DESC, r.submitted_at DESC"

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
# POST /admin/customer-employees  { "customer_id": 2, "employee_id": 3 }
@admin_bp.route("/admin/customer-employees", methods=["POST"])
def assign_employee_to_customer():
    auth_error = require_admin()
    if auth_error:
        return auth_error

    data = request.get_json(silent=True) or {}
    customer_id = data.get("customer_id")
    employee_id = data.get("employee_id")

    if not isinstance(customer_id, int) or not isinstance(employee_id, int):
        return jsonify({"error": "customer_id and employee_id must be integers"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            INSERT IGNORE INTO customer_employees (customer_id, employee_id)
            VALUES (%s, %s)
        """, (customer_id, employee_id))
        cursor.execute("""
            INSERT INTO audit_log (user_id, action, target_id)
            VALUES (%s, 'assign_customer_employee', %s)
        """, (session.get("user_id"), customer_id))
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    return jsonify({
        "message": "Employee assigned to customer",
        "customer_id": customer_id,
        "employee_id": employee_id
    }), 201


# GET /admin/permissions
@admin_bp.route("/admin/permissions", methods=["GET"])
def get_role_permissions():
    auth_error = require_admin()
    if auth_error:
        return auth_error

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT role, permission FROM role_permissions ORDER BY role, permission")
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return jsonify({"permissions": rows}), 200