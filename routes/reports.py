from datetime import date

from flask import Blueprint, jsonify, request, session

from config.db import get_db_connection

reports_bp = Blueprint("reports", __name__)

PROGRESS = ("pending", "in_progress", "completed")


def error(message, code=400):
    return jsonify(error=message), code


@reports_bp.post("/reports")
def save_report():
    if "user_id" not in session:
        return error("Please log in", 401)

    data = request.get_json(silent=True)
    try:
        day = date.fromisoformat(data["date"])
        tasks = [(str(t["title"]).strip(), str(t.get("description", "")),
                  float(t["hours"]), t["progress"]) for t in data["tasks"]]
    except (KeyError, TypeError, ValueError, AttributeError):
        return error("Send date and tasks")

    if not 0 <= (date.today() - day).days <= 7:
        return error("Date must be today or within the last 7 days")
    if not tasks or any(not 1 <= len(t[0]) <= 150 or not 0 < t[2] <= 24 or t[3] not in PROGRESS
                        for t in tasks):
        return error("Invalid task")
    if sum(t[2] for t in tasks) > 24:
        return error("Total hours exceed 24")

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM reports WHERE user_id = %s AND report_date = %s",
                    (session["user_id"], day.isoformat()))
        if cur.fetchall():
            return error("Report already exists for this date", 409)
        cur.execute(
            "INSERT INTO reports (user_id, report_date, status, blockers, next_plan, submitted_at) "
            "VALUES (%s, %s, 'submitted', %s, %s, CURRENT_TIMESTAMP)",
            (session["user_id"], day.isoformat(), str(data.get("blockers", "")), str(data.get("next_plan", ""))))
        report_id = cur.lastrowid
        for task in tasks:
            cur.execute("INSERT INTO report_tasks (report_id, title, description, hours, progress) "
                        "VALUES (%s, %s, %s, %s, %s)", (report_id, *task))
        conn.commit()
    finally:
        conn.close()
    return jsonify(id=report_id), 201


@reports_bp.get("/reports/<int:report_id>")
def view_report(report_id):
    if "user_id" not in session:
        return error("Please log in", 401)

    conn = get_db_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, user_id, report_date, status, blockers, next_plan, admin_remark "
                    "FROM reports WHERE id = %s", (report_id,))
        rows = cur.fetchall()
        # owner or admin only
        if not rows or (rows[0]["user_id"] != session["user_id"] and session.get("role") != "admin"):
            return error("Report not found", 404)
        report = rows[0]
        cur.execute("SELECT title, description, hours, progress FROM report_tasks "
                    "WHERE report_id = %s ORDER BY id", (report_id,))
        report["tasks"] = cur.fetchall()
    finally:
        conn.close()

    report["report_date"] = str(report["report_date"])
    for task in report["tasks"]:
        task["hours"] = float(task["hours"])
    return jsonify(report=report)
