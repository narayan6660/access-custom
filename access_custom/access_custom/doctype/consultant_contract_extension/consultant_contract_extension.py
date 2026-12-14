from access_custom.contract_lifecycle import validate_single_active_consultant_contract_action
# Copyright (c) 2026, Charan and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import add_months, getdate, nowdate

class ConsultantContractExtension(Document):
    def validate(self):
        # Auto-fetch details from contract if missing
        if self.contract:
            parent_doc = frappe.get_value(
                "Consultant Contract",
                self.contract,
                [
                    "organization",
                    "requesting_organization",
                    "team_lead_approver",
                    "hr_approver",
                    "ceo_approver",
                    "end_date",
                    "proposed_end_date",
                    "proposed_fee",
                    "compensation_amount"
                ],
                as_dict=True
            )
            if parent_doc:
                if not self.get("organization") and (parent_doc.organization or parent_doc.requesting_organization):
                    self.organization = parent_doc.organization or parent_doc.requesting_organization
                if not self.current_end_date:
                    self.current_end_date = parent_doc.end_date or parent_doc.proposed_end_date
                if not self.current_fee:
                    self.current_fee = parent_doc.proposed_fee or parent_doc.compensation_amount
                if not self.team_lead_approver and parent_doc.team_lead_approver:
                    self.team_lead_approver = parent_doc.team_lead_approver
                if not self.hr_approver and parent_doc.hr_approver:
                    self.hr_approver = parent_doc.hr_approver
                if not self.ceo_approver and parent_doc.ceo_approver:
                    self.ceo_approver = parent_doc.ceo_approver

        if self.get("organization") and not self.get("contract_template"):
            tpl_res = check_company_has_extension_template(self.organization)
            if tpl_res and tpl_res.get("has_template") and tpl_res.get("template_name"):
                self.contract_template = tpl_res["template_name"]

        # Auto-calculate revised end date
        if self.current_end_date and self.extension_months and not self.revised_end_date:
            self.revised_end_date = add_months(getdate(self.current_end_date), int(self.extension_months))
        
        # Auto-calculate total extension value
        fee = self.revised_fee or self.current_fee or 0
        if fee and self.extension_months:
            self.total_extension_value = float(fee) * int(self.extension_months)

        # Synchronize status with workflow_state
        if getattr(self, "workflow_state", None):
            self.status = self.workflow_state

        self.validate_pdf_attachments()
        self.validate_approver_permissions()
        if (self.workflow_state == "Contract Extended" or self.status == "Contract Extended"):
            self.validate_extension_documentation()
        validate_single_active_consultant_contract_action(self)

    def validate_pdf_attachments(self):
        val = getattr(self, "extension_appendix", None)
        if val:
            clean = val.split("?")[0].split("#")[0].lower().strip()
            if not clean.endswith(".pdf"):
                frappe.throw(
                    frappe._("Invalid Document Format: <b>Extension Agreement / Appendix</b> only accepts PDF (.pdf) files. Uploaded document is not permitted."),
                    title=frappe._("PDF Validation Error")
                )

    def validate_approver_permissions(self):
        state = self.workflow_state or self.status or "Draft"
        user = frappe.session.user
        roles = frappe.get_roles(user)
        is_admin = user == "Administrator" or "System Manager" in roles

        if self.is_new():
            return

        old_doc = self.get_doc_before_save()
        if not old_doc:
            return

        old_state = old_doc.workflow_state or old_doc.status or "Draft"
        if old_state == "Returned for Revision" and state != "Returned for Revision":
            is_cm = (user == self.owner) or ("Contract Manager" in roles) or is_admin
            if not is_cm:
                frappe.throw(frappe._("Only the Contract Manager is authorized to resubmit this document after revision."))

        # Restrict upload of extension appendix post-approval strictly to Contract Manager
        if self.docstatus == 1:
            if getattr(self, "extension_appendix", None) != getattr(old_doc, "extension_appendix", None):
                if getattr(old_doc, "extension_appendix", None):
                    frappe.throw(
                        frappe._("The Extension Agreement / Appendix has already been uploaded and finalized. It cannot be modified, replaced, or deleted."),
                        frappe.PermissionError
                    )
                is_cm = (user == self.owner) or ("Contract Manager" in roles) or is_admin
                if not is_cm:
                    frappe.throw(
                        frappe._("Only the Contract Manager is authorized to upload the Extension Agreement / Appendix."),
                        frappe.PermissionError
                    )

        if state == "Pending Team Lead Approval":
            is_lead = (self.team_lead_approver and user == self.team_lead_approver) or ("Team Lead" in roles) or is_admin
            if self.team_lead_remarks != old_doc.team_lead_remarks and not is_lead:
                frappe.throw(frappe._("Only the assigned Team Lead can enter Team Lead remarks."))
            if self.hr_remarks != old_doc.hr_remarks:
                frappe.throw(frappe._("Cannot enter HR remarks during Team Lead approval stage."))
            if self.ceo_remarks != old_doc.ceo_remarks:
                frappe.throw(frappe._("Cannot enter CEO remarks during Team Lead approval stage."))

        elif state == "Pending HR Review":
            is_hr = (self.hr_approver and user == self.hr_approver) or ("HR Manager" in roles) or ("HR User" in roles) or is_admin
            if self.hr_remarks != old_doc.hr_remarks and not is_hr:
                frappe.throw(frappe._("Only the assigned HR Approver can enter HR remarks."))
            if self.team_lead_remarks != old_doc.team_lead_remarks:
                frappe.throw(frappe._("Cannot edit Team Lead remarks during HR Review stage."))
            if self.ceo_remarks != old_doc.ceo_remarks:
                frappe.throw(frappe._("Cannot enter CEO remarks during HR Review stage."))

        elif state == "Pending CEO Approval":
            is_ceo = (self.ceo_approver and user == self.ceo_approver) or ("CEO Approver" in roles) or is_admin
            if self.ceo_remarks != old_doc.ceo_remarks and not is_ceo:
                frappe.throw(frappe._("Only the assigned CEO Approver can enter CEO remarks."))
            if self.team_lead_remarks != old_doc.team_lead_remarks:
                frappe.throw(frappe._("Cannot edit Team Lead remarks during CEO stage."))
            if self.hr_remarks != old_doc.hr_remarks:
                frappe.throw(frappe._("Cannot edit HR remarks during CEO stage."))

    def validate_extension_documentation(self):
        missing = []
        if not self.get("extension_appendix"):
            missing.append("upload the signed <b>Extension Agreement / Appendix (PDF)</b>")
        if not self.get("extension_date"):
            missing.append("select the <b>Extension / Documentation Date</b>")
        if missing:
            frappe.throw(
                frappe._("Please {0} in the <b>Documentation</b> section before extending the contract.").format(" and ".join(missing)),
                frappe.ValidationError,
            )

    def before_submit(self):
        user = frappe.session.user
        roles = frappe.get_roles(user)
        is_admin = user == "Administrator" or "System Manager" in roles
        is_cm = is_admin or ("Contract Manager" in roles) or (self.owner == user)
        if not is_cm:
            frappe.throw(
                frappe._("Only the Contract Manager is authorized to upload the documentation and extend the contract."),
                frappe.PermissionError,
            )
        self.validate_extension_documentation()

    def on_submit(self):
        # Update parent contract's end date, proposed fee, and log extension
        if self.contract and self.revised_end_date:
            parent = frappe.get_doc("Consultant Contract", self.contract)
            parent.db_set("end_date", self.revised_end_date, update_modified=False)
            parent.db_set("proposed_end_date", self.revised_end_date, update_modified=False)
            if self.revised_fee:
                parent.db_set("proposed_fee", self.revised_fee, update_modified=False)
                parent.db_set("compensation_amount", self.revised_fee, update_modified=False)
            
            # Add extension comment in parent contract's timeline
            parent.add_comment(
                comment_type="Info",
                text=f"Consultant Contract Extension {self.name} approved. Revised End Date: {self.revised_end_date}" + (f", Revised Monthly Fee: {self.revised_fee}" if self.revised_fee else "")
            )

            frappe.msgprint(
                msg=f"Parent Contract {self.contract} updated with revised end date: {self.revised_end_date}",
                title="Contract Extended",
                indicator="green"
            )


@frappe.whitelist()
def record_extension_approver_decision(name, decision_field, decision_val, remarks_field=None, remarks_val=None):
    if not frappe.has_permission("Consultant Contract Extension", "write", doc=name):
        frappe.throw(frappe._("Not permitted to action this extension."), frappe.PermissionError)

    doc = frappe.get_doc("Consultant Contract Extension", name)
    user = frappe.session.user
    roles = frappe.get_roles(user)
    is_admin = user == "Administrator" or "System Manager" in roles

    if decision_field == "team_lead_decision":
        if not (is_admin or "Team Lead" in roles or (doc.team_lead_approver and user == doc.team_lead_approver)):
            frappe.throw(frappe._("Only the assigned Team Lead Approver is authorized to action this step."), frappe.PermissionError)
    elif decision_field == "hr_decision":
        if not (is_admin or "HR Manager" in roles or "HR User" in roles or (doc.hr_approver and user == doc.hr_approver)):
            frappe.throw(frappe._("Only the assigned HR Approver is authorized to action this step."), frappe.PermissionError)
    elif decision_field == "ceo_decision":
        if not (is_admin or "CEO Approver" in roles or (doc.ceo_approver and user == doc.ceo_approver)):
            frappe.throw(frappe._("Only the assigned CEO Approver is authorized to action this step."), frappe.PermissionError)

    if decision_field:
        doc.db_set(decision_field, decision_val, update_modified=False)
    if remarks_field and remarks_val is not None:
        doc.db_set(remarks_field, remarks_val, update_modified=False)

    frappe.db.commit()
    return {"status": "success", "decision_val": decision_val, "remarks_val": remarks_val}


@frappe.whitelist()
def check_company_has_extension_template(company):
    if not company:
        return {"has_template": False, "template_name": None}
    clean_company = company.strip()
    if clean_company.lower() == "access health international-sea":
        return {"has_template": False, "template_name": None}

    res = frappe.db.sql("""
        SELECT name, company FROM `tabContract Template`
        WHERE (company = %(company)s OR LOWER(TRIM(company)) = LOWER(TRIM(%(company)s)))
          AND (name LIKE '%%Consultant%%' OR title LIKE '%%Consultant%%')
          AND (name LIKE '%%Extension%%' OR title LIKE '%%Extension%%')
          AND name NOT LIKE '%%Employment%%'
        ORDER BY creation DESC
        LIMIT 1
    """, {"company": clean_company}, as_dict=True)

    if res and res[0].get("name"):
        return {
            "has_template": True,
            "template_name": res[0]["name"],
            "matched_company": res[0].get("company"),
        }
    return {"has_template": False, "template_name": None}


@frappe.whitelist()
def get_consultant_extension_templates(doctype, txt, searchfield, start, page_len, filters=None):
    start = int(start or 0)
    page_len = int(page_len or 20)

    if isinstance(filters, str):
        import json
        try:
            filters = json.loads(filters)
        except Exception:
            filters = {}
    elif not filters:
        filters = {}

    company = (filters.get("company") or "").strip()
    if company.lower() == "access health international-sea":
        return []

    conds = [
        "(name LIKE %(con_pattern)s OR title LIKE %(con_pattern)s)",
        "(name LIKE %(ext_pattern)s OR title LIKE %(ext_pattern)s)",
        "(name NOT LIKE %(emp_pattern)s AND title NOT LIKE %(emp_pattern)s)",
        "COALESCE(company, '') != 'ACCESS Health International-SEA'",
    ]
    params = {
        "con_pattern": "%Consultant%",
        "ext_pattern": "%Extension%",
        "emp_pattern": "%Employment%",
        "txt": f"%{txt or ''}%",
        "start": start,
        "page_len": page_len,
    }
    if company:
        conds.append("(company = %(company)s OR LOWER(TRIM(company)) = LOWER(TRIM(%(company)s)))")
        params["company"] = company

    cond_sql = " AND ".join(conds)
    return frappe.db.sql(f"""
        SELECT name, company
        FROM `tabContract Template`
        WHERE {cond_sql}
          AND (name LIKE %(txt)s OR title LIKE %(txt)s)
        ORDER BY name ASC
        LIMIT %(start)s, %(page_len)s
    """, params)
