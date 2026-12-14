import frappe


def execute():
    """Ensure Job Requisition remains submittable after core hrms migrations."""
    if not frappe.db.exists("DocType", "Job Requisition"):
        return

    if not frappe.db.get_value("DocType", "Job Requisition", "is_submittable"):
        frappe.db.set_value("DocType", "Job Requisition", "is_submittable", 1, update_modified=False)

    if not frappe.db.exists("Custom Field", "Job Requisition-amended_from"):
        doc = frappe.get_doc({
            "doctype": "Custom Field",
            "dt": "Job Requisition",
            "fieldname": "amended_from",
            "label": "Amended From",
            "fieldtype": "Link",
            "options": "Job Requisition",
            "insert_after": "connections_tab",
            "no_copy": 1,
            "print_hide": 1,
            "read_only": 1,
            "search_index": 1,
        })
        doc.insert()

    if not frappe.db.has_column("Job Requisition", "amended_from"):
        frappe.db.updatedb("Job Requisition")

    frappe.clear_cache(doctype="Job Requisition")
