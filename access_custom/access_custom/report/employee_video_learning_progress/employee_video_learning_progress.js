// Copyright (c) 2026, ACCESS Health and contributors
// For license information, please see license.txt

frappe.query_reports["Employee Video Learning Progress"] = {
    "filters": [
        {
            "fieldname": "employee",
            "label": __("Employee"),
            "fieldtype": "Link",
            "options": "Employee"
        },
        {
            "fieldname": "department",
            "label": __("Department"),
            "fieldtype": "Link",
            "options": "Department"
        }
    ]
};
