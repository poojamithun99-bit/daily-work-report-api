from flask import Blueprint, jsonify, request, session
from config.db import get_db_connection

employee_bp = Blueprint("employee", __name__)


def run_query(sql, params):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        cursor.close()
        return rows
    finally:
        conn.close()


def get_current_user():
    if "user_id" not in session:
        return None, (jsonify(error="Please log in"), 401)
    rows = run_query(
        "SELECT id, full_name, email, role, department, is_active "
        "FROM users WHERE id = %s",
        (session["user_id"],),
    )
    if not rows or not rows[0]["is_active"]:
        return None, (jsonify(error="Account not active"), 403)
    return rows[0], None


@employee_bp.get("/employees/me")
def my_profile():
    user, error = get_current_user()
    if error:
        return error
    return jsonify(user)


@employee_bp.get("/reports/mine")
def my_reports():
    user, error = get_current_user()
    if error:
        return error

    page = max(request.args.get("page", 1, type=int), 1)
    limit = min(max(request.args.get("limit", 10, type=int), 1), 100)

    reports = run_query(
        "SELECT id, report_date, status, blockers, next_plan, admin_remark, "
        "submitted_at, reviewed_at FROM reports "
        "WHERE user_id = %s ORDER BY report_date DESC, id DESC "
        "LIMIT %s OFFSET %s",
        (user["id"], limit, (page - 1) * limit),
    )

    for report in reports:
        tasks = run_query(
            "SELECT id, title, description, hours, progress "
            "FROM report_tasks WHERE report_id = %s ORDER BY id",
            (report["id"],),
        )
        for task in tasks:
            if task["hours"] is not None:
                task["hours"] = float(task["hours"])
        report["tasks"] = tasks
        for key in ("report_date", "submitted_at", "reviewed_at"):
            if report[key] is not None:
                report[key] = str(report[key])

    return jsonify(page=page, limit=limit, reports=reports)