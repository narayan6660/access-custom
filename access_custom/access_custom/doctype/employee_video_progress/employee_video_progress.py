# Copyright (c) 2026, ACCESS Health and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class EmployeeVideoProgress(Document):
    def validate(self):
        if not self.employee:
            frappe.throw("Employee is required.")
        if not self.video:
            frappe.throw("Video is required.")
