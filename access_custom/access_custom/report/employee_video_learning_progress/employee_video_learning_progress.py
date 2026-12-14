# Copyright (c) 2026, ACCESS Health and contributors
# For license information, please see license.txt

import frappe

def execute(filters=None):
    if not filters:
        filters = {}

    columns = [
        {"label": "Employee ID", "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
        {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 170},
        {"label": "Department", "fieldname": "department", "fieldtype": "Link", "options": "Department", "width": 140},
        {"label": "Designation", "fieldname": "designation", "fieldtype": "Link", "options": "Designation", "width": 140},
        {"label": "Videos Completed", "fieldname": "completed_count", "fieldtype": "Int", "width": 130},
        {"label": "Total Videos", "fieldname": "total_videos", "fieldtype": "Int", "width": 110},
        {"label": "Completion %", "fieldname": "completion_pct", "fieldtype": "Percent", "width": 120},
        {"label": "Last Watched Date", "fieldname": "last_watched", "fieldtype": "Date", "width": 130}
    ]

    total_videos = frappe.db.count("Video Library Item")

    conditions = ["emp.status = 'Active'"]
    values = {}

    if filters.get("department"):
        conditions.append("emp.department = %(department)s")
        values["department"] = filters.get("department")

    if filters.get("employee"):
        conditions.append("emp.name = %(employee)s")
        values["employee"] = filters.get("employee")

    # If logged in user is only Employee (not HR or Admin), restrict to their own progress
    user = frappe.session.user
    roles = frappe.get_roles(user)
    is_manager = any(r in roles for r in ["System Manager", "HR Manager", "HR User", "Administrator"])
    if not is_manager:
        emp_name = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")
        if emp_name:
            conditions.append("emp.name = %(current_emp)s")
            values["current_emp"] = emp_name

    where_clause = " AND ".join(conditions)

    sql = f"""
        SELECT 
            emp.name AS employee,
            emp.employee_name,
            emp.department,
            emp.designation,
            COUNT(DISTINCT evp.video) AS completed_count,
            MAX(DATE(evp.watched_on)) AS last_watched
        FROM `tabEmployee` emp
        LEFT JOIN `tabEmployee Video Progress` evp 
            ON evp.employee = emp.name AND evp.status = 'Completed'
        WHERE {where_clause}
        GROUP BY emp.name, emp.employee_name, emp.department, emp.designation
        ORDER BY completed_count DESC, emp.employee_name ASC
    """

    data = frappe.db.sql(sql, values, as_dict=True)

    for row in data:
        row["total_videos"] = total_videos
        row["completion_pct"] = round((row["completed_count"] / total_videos * 100), 1) if total_videos else 0.0

    return columns, data
