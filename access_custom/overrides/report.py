import os
import frappe
from frappe.core.doctype.report.report import Report
from frappe.desk.query_report import get_report_doc, get_script as _orig_get_script
from frappe.model.utils import render_include


class CustomReport(Report):
    def execute_module(self, filters):
        if self.name == "Employee Leave Balance Summary":
            from access_custom.custom_reports.employee_leave_balance_summary.employee_leave_balance_summary import (
                execute,
            )
            return execute(filters)
        return super().execute_module(filters)


@frappe.whitelist()
def custom_get_script(report_name):
    res = _orig_get_script(report_name)
    report = get_report_doc(report_name)
    target_name = getattr(report, "reference_report", None) or getattr(report, "report_name", None) or report.name
    if target_name == "Employee Leave Balance Summary":
        js_path = frappe.get_app_path(
            "access_custom",
            "custom_reports",
            "employee_leave_balance_summary",
            "employee_leave_balance_summary.js",
        )
        if os.path.exists(js_path):
            with open(js_path, "r", encoding="utf-8") as f:
                script = f.read() + "\n\n//# sourceURL=employee_leave_balance_summary.js"
            res["script"] = render_include(script)
    return res
