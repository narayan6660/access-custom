// Copyright (c) 2026, ACCESS Health and contributors
// For license information, please see license.txt

frappe.query_reports["Video Progress Tracker"] = {
    "filters": [
        {
            "fieldname": "view_by",
            "label": __("View Mode"),
            "fieldtype": "Select",
            "options": ["Employee Summary (Progress %)", "Detailed Video Watch Log"],
            "default": "Employee Summary (Progress %)",
            "reqd": 1
        },
        {
            "fieldname": "company",
            "label": __("Company"),
            "fieldtype": "Link",
            "options": "Company"
        },
        {
            "fieldname": "department",
            "label": __("Department"),
            "fieldtype": "Link",
            "options": "Department"
        },
        {
            "fieldname": "employee",
            "label": __("Employee"),
            "fieldtype": "Link",
            "options": "Employee"
        },
        {
            "fieldname": "video",
            "label": __("Video"),
            "fieldtype": "Link",
            "options": "Video Library Item"
        }
    ],
    onload: function(report) {
        frappe.breadcrumbs.add("Library");
    }
};
