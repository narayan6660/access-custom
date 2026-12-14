# Copyright (c) 2026, ACCESS Health and contributors
# For license information, please see license.txt

import frappe

def execute(filters=None):
    if not filters:
        filters = {}

    user = frappe.session.user
    roles = frappe.get_roles(user)
    is_manager = any(r in roles for r in ["System Manager", "CRM Manager", "HR Manager", "HR User", "Administrator"])

    current_emp = None
    if not is_manager:
        current_emp = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")
        if not current_emp:
            current_emp = frappe.db.get_value("Employee", {"company_email": user, "status": "Active"}, "name")

    view_by = filters.get("view_by", "Employee Summary (Progress %)")
    total_videos = frappe.db.count("Video Library Item")

    if view_by == "Employee Summary (Progress %)":
        columns = [
            {"label": "Employee ID", "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
            {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 180},
            {"label": "Company", "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 160},
            {"label": "Department", "fieldname": "department", "fieldtype": "Link", "options": "Department", "width": 160},
            {"label": "Videos Completed (90%+)", "fieldname": "completed_count", "fieldtype": "Int", "width": 170},
            {"label": "Total Library Videos", "fieldname": "total_videos", "fieldtype": "Int", "width": 130},
            {"label": "Watch Progress %", "fieldname": "avg_watch_pct", "fieldtype": "Percent", "width": 130},
            {"label": "Status", "fieldname": "learning_status", "fieldtype": "Data", "width": 130},
            {"label": "Last Watched Date", "fieldname": "last_watched", "fieldtype": "Date", "width": 130}
        ]

        conditions = ["emp.status = 'Active'"]
        values = {}

        if current_emp:
            conditions.append("emp.name = %(current_emp)s")
            values["current_emp"] = current_emp
        elif filters.get("employee"):
            conditions.append("emp.name = %(employee)s")
            values["employee"] = filters.get("employee")

        if filters.get("company"):
            conditions.append("emp.company = %(company)s")
            values["company"] = filters.get("company")

        if filters.get("department"):
            conditions.append("emp.department = %(department)s")
            values["department"] = filters.get("department")

        where_clause = " AND ".join(conditions)

        sql = f"""
            SELECT 
                emp.name AS employee,
                emp.employee_name,
                emp.company,
                emp.department,
                emp.designation,
                SUM(CASE WHEN evp.status = 'Completed' THEN 1 ELSE 0 END) AS completed_count,
                MAX(COALESCE(evp.progress_pct, 0)) AS avg_watch_pct,
                MAX(DATE(evp.watched_on)) AS last_watched
            FROM `tabEmployee` emp
            LEFT JOIN `tabEmployee Video Progress` evp ON evp.employee = emp.name
            WHERE {where_clause}
            GROUP BY emp.name, emp.employee_name, emp.company, emp.department, emp.designation
            ORDER BY completed_count DESC, avg_watch_pct DESC, emp.employee_name ASC
        """

        data = frappe.db.sql(sql, values, as_dict=True)
        for row in data:
            row["total_videos"] = total_videos
            row["completed_count"] = int(row["completed_count"] or 0)
            row["avg_watch_pct"] = round(float(row["avg_watch_pct"] or 0), 1)

            if row["completed_count"] >= total_videos and total_videos > 0:
                row["learning_status"] = "✅ Completed"
            elif row["avg_watch_pct"] > 0:
                row["learning_status"] = f"⏳ In Progress ({row['avg_watch_pct']}%)"
            else:
                row["learning_status"] = "⚪ Not Started"

        # Chart: When a single employee is chosen
        chart = None
        if filters.get("employee") and len(data) == 1:
            emp_row = data[0]
            pct = emp_row["avg_watch_pct"]
            remaining_pct = max(0.0, round(100.0 - pct, 1))

            chart = {
                "data": {
                    "labels": [f"Watched ({pct}%)", f"Remaining ({remaining_pct}%)"],
                    "datasets": [{"name": "Watch Progress", "values": [pct, remaining_pct]}]
                },
                "type": "donut",
                "colors": ["#16a34a" if pct >= 90 else "#f59e0b", "#cbd5e1"]
            }

        return columns, data, None, chart

    else:
        # Detailed Video-by-Video Watch Log
        columns = [
            {"label": "Employee ID", "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
            {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 180},
            {"label": "Company", "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 160},
            {"label": "Video ID", "fieldname": "video", "fieldtype": "Link", "options": "Video Library Item", "width": 130},
            {"label": "Video Title", "fieldname": "video_title", "fieldtype": "Data", "width": 240},
            {"label": "Time Watched", "fieldname": "time_watched", "fieldtype": "Data", "width": 130},
            {"label": "Duration", "fieldname": "video_duration", "fieldtype": "Data", "width": 130},
            {"label": "Watch %", "fieldname": "progress_pct", "fieldtype": "Percent", "width": 110},
            {"label": "Status", "fieldname": "status", "fieldtype": "Data", "width": 120},
            {"label": "Last Watched Date", "fieldname": "watched_on", "fieldtype": "Datetime", "width": 160}
        ]

        conditions = ["1=1"]
        values = {}

        if current_emp:
            conditions.append("evp.employee = %(current_emp)s")
            values["current_emp"] = current_emp
        elif filters.get("employee"):
            conditions.append("evp.employee = %(employee)s")
            values["employee"] = filters.get("employee")

        if filters.get("company"):
            conditions.append("emp.company = %(company)s")
            values["company"] = filters.get("company")

        if filters.get("video"):
            conditions.append("evp.video = %(video)s")
            values["video"] = filters.get("video")

        where_clause = " AND ".join(conditions)

        sql = f"""
            SELECT 
                evp.employee,
                evp.employee_name,
                emp.company,
                evp.video,
                evp.video_title,
                evp.time_watched,
                evp.video_duration,
                evp.progress_pct,
                evp.status,
                evp.watched_on
            FROM `tabEmployee Video Progress` evp
            LEFT JOIN `tabEmployee` emp ON emp.name = evp.employee
            WHERE {where_clause}
            ORDER BY evp.watched_on DESC
        """

        data = frappe.db.sql(sql, values, as_dict=True)
        return columns, data, None, None
