import csv
import io
from flask import Blueprint, Response, session
from config.db import get_db_connection
from auth_middleware import require_admin

export_bp = Blueprint("export", __name__)


# GET /admin/reports/export
@export_bp.route("/admin/reports/export", methods=["GET"])
def export_csv():
    auth_error = require_admin()
    if auth_error:
        return auth_error

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                r.id,
                u.full_name AS employee_name,
                u.email AS employee_email,
                u.department,
                r.report_date,
                r.status,
                COUNT(t.id) AS task_count,
                COALESCE(SUM(t.hours), 0) AS total_hours,
                GROUP_CONCAT(t.title SEPARATOR ' | ') AS task_titles,
                r.blockers,
                r.next_plan,
                r.admin_remark,
                r.submitted_at
            FROM reports r
            JOIN users u ON r.user_id = u.id
            LEFT JOIN report_tasks t ON t.report_id = r.id
            GROUP BY r.id
            ORDER BY r.report_date DESC, r.submitted_at DESC
        """)
        rows = cursor.fetchall()

        cursor.execute("""
            INSERT INTO audit_log (user_id, action, target_id)
            VALUES (%s, %s, NULL)
        """, (session.get("user_id"), "export_reports_csv"))
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Report ID",
        "Employee Name",
        "Email",
        "Department",
        "Report Date",
        "Status",
        "Task Count",
        "Total Hours",
        "Task Titles",
        "Blockers",
        "Next Plan",
        "Admin Remark",
        "Submitted At"
    ])
    for row in rows:
        writer.writerow([
            row["id"],
            row["employee_name"],
            row["employee_email"],
            row["department"] or "",
            row["report_date"],
            row["status"],
            row["task_count"],
            row["total_hours"],
            row["task_titles"] or "",
            row["blockers"] or "",
            row["next_plan"] or "",
            row["admin_remark"] or "",
            row["submitted_at"] or ""
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=daily_work_reports.csv"}
    )