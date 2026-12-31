import csv
import io
from flask import Blueprint, Response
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
                u.display_name AS employee_name,
                u.email AS employee_email,
                r.work_date,
                r.description,
                GROUP_CONCAT(f.original_filename SEPARATOR ', ') AS attachments,
                COUNT(f.id) AS attachment_count,
                r.created_at
            FROM work_reports r
            JOIN users u ON r.user_id = u.id
            LEFT JOIN work_report_files f ON f.work_report_id = r.id
            GROUP BY r.id
            ORDER BY r.work_date DESC, r.created_at DESC
        """)
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Report ID",
        "Employee Name",
        "Email",
        "Work Date",
        "Description",
        "Attachment Count",
        "Attachments",
        "Created At"
    ])
    for row in rows:
        writer.writerow([
            row["id"],
            row["employee_name"],
            row["employee_email"],
            row["work_date"],
            row["description"],
            row["attachment_count"],
            row["attachments"] or "",
            row["created_at"]
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=daily_work_reports.csv"}
    )