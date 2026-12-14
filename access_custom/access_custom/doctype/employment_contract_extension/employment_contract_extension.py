# Copyright (c) 2026, Charan and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import add_days, add_months, getdate, nowdate


FINAL_STATES = ["Contract Extended", "Approved", "Rejected"]


class EmploymentContractExtension(Document):
    def validate(self):
        if self.contract:
            parent_doc = frappe.db.get_value(
                "Employment Contract",
                self.contract,
                [
                    "status",
                    "workflow_state",
                    "engagement_type",
                    "employee_name",
                    "requesting_organization",
                    "organization",
                    "project",
                    "project_name",
                    "team_lead_approver",
                    "hr_approver",
                    "ceo_approver",
                    "proposed_end_date",
                    "compensation_amount",
                ],
                as_dict=True,
            )
            if parent_doc:
                parent_state = parent_doc.workflow_state or parent_doc.status
                if self.is_new() and parent_state != "Active":
                    frappe.throw(
                        frappe._("Contract Extension can only be created for an <b>Active</b> Employment Contract."),
                        frappe.ValidationError,
                    )
                if self.is_new() and parent_doc.engagement_type != "Fixed Term":
                    frappe.throw(
                        frappe._("Contract Extension is only available for <b>Fixed Term</b> Employment Contracts (not Open-ended contracts)."),
                        frappe.ValidationError,
                    )

                if not self.employee_name and parent_doc.employee_name:
                    self.employee_name = parent_doc.employee_name
                if not self.organization and (parent_doc.organization or parent_doc.requesting_organization):
                    self.organization = parent_doc.organization or parent_doc.requesting_organization
                if not self.project_name and (parent_doc.project_name or parent_doc.project):
                    self.project_name = parent_doc.project_name or parent_doc.project
                if not self.current_end_date and parent_doc.proposed_end_date:
                    self.current_end_date = parent_doc.proposed_end_date
                if not self.current_fee and parent_doc.compensation_amount:
                    self.current_fee = parent_doc.compensation_amount
                if not self.team_lead_approver and parent_doc.team_lead_approver:
                    self.team_lead_approver = parent_doc.team_lead_approver
                if not self.hr_approver and parent_doc.hr_approver:
                    self.hr_approver = parent_doc.hr_approver
                if not self.ceo_approver and parent_doc.ceo_approver:
                    self.ceo_approver = parent_doc.ceo_approver

        if self.organization and not self.get("contract_template"):
            tpl_res = check_company_has_extension_template(self.organization)
            if tpl_res and tpl_res.get("has_template") and tpl_res.get("template_name"):
                self.contract_template = tpl_res["template_name"]

        if not self.get("extension_date"):
            self.extension_date = nowdate()

        if not self.get("extension_start_date"):
            if self.current_end_date:
                self.extension_start_date = add_days(getdate(self.current_end_date), 1)
            else:
                self.extension_start_date = self.extension_date or nowdate()

        if self.extension_months and not self.revised_end_date:
            base_date = getdate(self.current_end_date) if self.current_end_date else getdate(self.extension_start_date or nowdate())
            self.revised_end_date = add_months(base_date, int(self.extension_months))

        fee = self.revised_fee or self.current_fee or 0
        if fee and self.extension_months:
            self.total_extension_value = float(fee) * int(self.extension_months)

        if getattr(self, "workflow_state", None):
            self.status = self.workflow_state

        self.validate_pdf_attachments()
        self.validate_approver_permissions()
        validate_single_active_employment_extension(self)

    def validate_pdf_attachments(self):
        val = getattr(self, "extension_appendix", None)
        if val:
            clean = val.split("?")[0].split("#")[0].lower().strip()
            if not clean.endswith(".pdf"):
                frappe.throw(
                    frappe._("Invalid Document Format: <b>Extension Agreement / Appendix</b> only accepts PDF (.pdf) files. Uploaded document is not permitted."),
                    title=frappe._("PDF Validation Error"),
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

        if self.docstatus == 1:
            if getattr(self, "extension_appendix", None) != getattr(old_doc, "extension_appendix", None):
                if getattr(old_doc, "extension_appendix", None):
                    frappe.throw(
                        frappe._("The Extension Agreement / Appendix has already been uploaded and finalized. It cannot be modified, replaced, or deleted."),
                        frappe.PermissionError,
                    )
                is_cm = (user == self.owner) or ("Contract Manager" in roles) or is_admin
                if not is_cm:
                    frappe.throw(
                        frappe._("Only the Contract Manager is authorized to upload the Extension Agreement / Appendix."),
                        frappe.PermissionError,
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

    def before_submit(self):
        user = frappe.session.user
        roles = frappe.get_roles(user)
        is_admin = user == "Administrator" or "System Manager" in roles
        is_cm = is_admin or ("Contract Manager" in roles) or (self.owner == user)
        if not is_cm:
            frappe.throw(
                frappe._("Only the Contract Manager can finalize and extend the contract after uploading the documentation."),
                frappe.PermissionError,
            )
        if not self.get("extension_appendix"):
            frappe.throw(
                frappe._("Please upload the signed <b>Extension Agreement / Appendix (PDF)</b> in the <b>Documentation</b> section before extending the contract."),
                frappe.ValidationError,
            )
        if not self.get("documentation_date"):
            frappe.throw(
                frappe._("Please select the <b>Extension / Documentation Date</b> in the <b>Documentation</b> section before extending the contract."),
                frappe.ValidationError,
            )

    def on_submit(self):
        if self.contract and self.revised_end_date:
            parent = frappe.get_doc("Employment Contract", self.contract)
            if parent.engagement_type == "Open-ended":
                parent.engagement_type = "Fixed Term"
            parent.proposed_end_date = self.revised_end_date
            if self.revised_fee:
                parent.compensation_amount = self.revised_fee
                parent.annual_ctc = round(float(self.revised_fee) * 12, 2)

            parent.calculate_tenure_and_end_date()
            parent.calculate_salary_breakup()

            updates = {
                "engagement_type": parent.engagement_type,
                "proposed_end_date": parent.proposed_end_date,
                "contract_tenure": parent.contract_tenure,
                "initial_tenure_value": parent.initial_tenure_value,
                "total_contract_value": parent.total_contract_value,
            }
            if self.revised_fee:
                updates.update({
                    "compensation_amount": parent.compensation_amount,
                    "annual_ctc": parent.annual_ctc,
                    "basic_monthly": parent.basic_monthly,
                    "basic_annual": parent.basic_annual,
                    "hra_monthly": parent.hra_monthly,
                    "hra_annual": parent.hra_annual,
                    "lta_monthly": parent.lta_monthly,
                    "lta_annual": parent.lta_annual,
                    "other_allowance_monthly": parent.other_allowance_monthly,
                    "other_allowance_annual": parent.other_allowance_annual,
                })

            parent.db_set(updates, update_modified=False)

            parent.add_comment(
                comment_type="Info",
                text=(
                    f"Employment Contract Extension {self.name} approved. Revised End Date: {self.revised_end_date}"
                    + (f", Revised Monthly Gross: {self.revised_fee}" if self.revised_fee else "")
                ),
            )

            frappe.msgprint(
                msg=f"Parent Employment Contract {self.contract} updated with revised end date: {self.revised_end_date}",
                title="Employment Contract Extended",
                indicator="green",
            )


@frappe.whitelist()
def check_active_employment_extension(contract_id, current_docname=None):
    """Checks if any active Employment Contract Extension is already in progress for the contract."""
    if not contract_id:
        return {"active": False}

    filters = {
        "contract": contract_id,
        "docstatus": ["<", 2],
    }
    if current_docname:
        filters["name"] = ["!=", current_docname]

    recs = frappe.get_all(
        "Employment Contract Extension",
        filters=filters,
        fields=["name", "workflow_state", "status"],
        order_by="creation desc",
    )
    for rec in recs:
        st = rec.get("workflow_state") or rec.get("status") or "In Progress"
        if st not in FINAL_STATES:
            return {
                "active": True,
                "doctype": "Employment Contract Extension",
                "name": rec["name"],
                "status": st,
                "route": "employment-contract-extension",
            }
    return {"active": False}


def validate_single_active_employment_extension(doc):
    if not doc or not doc.get("contract"):
        return
    is_new = not getattr(doc, "name", None) or (hasattr(doc, "is_new") and doc.is_new())
    res = check_active_employment_extension(
        contract_id=doc.contract,
        current_docname=None if is_new else doc.name,
    )
    if res.get("active"):
        frappe.throw(
            frappe._(
                "<b>Concurrent Action Blocked:</b> Cannot create or submit <b>{0}</b> for Employment Contract <b>{1}</b>. "
                "An active <b>{2}</b> (<a href='/app/{3}/{4}'><b>{4}</b></a>) is currently in progress (Status: <b>{5}</b>). "
                "Only one extension request can be active at a time until completed or rejected."
            ).format(
                doc.doctype,
                doc.contract,
                res["doctype"],
                res["route"],
                res["name"],
                res["status"],
            ),
            title=frappe._("Active Extension In Progress"),
        )


@frappe.whitelist()
def record_employment_extension_approver_decision(
    name, decision_field, decision_val, remarks_field=None, remarks_val=None
):
    if not frappe.has_permission("Employment Contract Extension", "write", doc=name):
        frappe.throw(frappe._("Not permitted to action this extension."), frappe.PermissionError)

    doc = frappe.get_doc("Employment Contract Extension", name)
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

    res = frappe.db.sql("""
        SELECT name, company FROM `tabContract Template`
        WHERE (company = %(company)s OR LOWER(TRIM(company)) = LOWER(TRIM(%(company)s)))
          AND (name LIKE '%%Employment%%' OR title LIKE '%%Employment%%')
          AND (name LIKE '%%Extension%%' OR title LIKE '%%Extension%%')
          AND name NOT LIKE '%%Consultant%%'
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
def get_employment_extension_templates(doctype, txt, searchfield, start, page_len, filters=None):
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

    company = filters.get("company")
    conds = [
        "(name LIKE %(emp_pattern)s OR title LIKE %(emp_pattern)s)",
        "(name LIKE %(ext_pattern)s OR title LIKE %(ext_pattern)s)",
        "(name NOT LIKE %(con_pattern)s AND title NOT LIKE %(con_pattern)s)",
    ]
    params = {
        "emp_pattern": "%Employment%",
        "ext_pattern": "%Extension%",
        "con_pattern": "%Consultant%",
        "txt": f"%{txt or ''}%",
        "start": start,
        "page_len": page_len,
    }
    if company:
        conds.append("(company = %(company)s OR LOWER(TRIM(company)) = LOWER(TRIM(%(company)s)))")
        params["company"] = company.strip()

    cond_sql = " AND ".join(conds)
    return frappe.db.sql(f"""
        SELECT name, company
        FROM `tabContract Template`
        WHERE {cond_sql}
          AND (name LIKE %(txt)s OR title LIKE %(txt)s)
        ORDER BY name ASC
        LIMIT %(start)s, %(page_len)s
    """, params)
