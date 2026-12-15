import frappe
from frappe import _
from frappe.utils import getdate, nowdate

def auto_renew_annual_leave_policy():
    """
    Scheduled daily job:
    Automatically renews the annual Leave Policy Assignment for active employees
    whose previous leave policy assignment has ended and who do not yet have an
    assignment for the current calendar year.

    Strictly preserves standard ERPNext leave calculations by instantiating and submitting
    a standard LeavePolicyAssignment document, allowing Frappe HR's native calculation engine
    to handle all allocations, pro-rations, and carry-forwards.
    """
    today = getdate(nowdate())
    current_year = today.year
    year_start = f"{current_year}-01-01"
    year_end = f"{current_year}-12-31"

    # Only process active employees
    active_employees = frappe.get_all(
        "Employee",
        filters={"status": "Active"},
        fields=["name", "employee_name", "date_of_joining", "relieving_date"]
    )

    for emp in active_employees:
        try:
            # Check if employee already has an active submitted assignment covering this year
            existing = frappe.db.sql("""
                SELECT name FROM `tabLeave Policy Assignment`
                WHERE employee = %s
                  AND docstatus = 1
                  AND effective_from <= %s
                  AND effective_to >= %s
                LIMIT 1
            """, (emp.name, year_end, year_start))

            if existing:
                continue

            # Find employee's most recent submitted Leave Policy Assignment
            prev_assignment = frappe.db.sql("""
                SELECT leave_policy, carry_forward 
                FROM `tabLeave Policy Assignment`
                WHERE employee = %s AND docstatus = 1
                ORDER BY effective_to DESC, creation DESC
                LIMIT 1
            """, (emp.name,), as_dict=True)

            # If the employee never had a policy assigned by HR, skip them so HR can assign their initial policy
            if not prev_assignment or not prev_assignment[0].leave_policy:
                continue

            policy_name = prev_assignment[0].leave_policy
            carry_forward = prev_assignment[0].carry_forward

            # If the employee joined in the current year AFTER Jan 1st, pro-rate from their joining date
            effective_from = year_start
            if emp.date_of_joining and getdate(emp.date_of_joining) > getdate(year_start):
                effective_from = emp.date_of_joining

            # Respect relieving_date if employee is scheduled to leave within the current year
            effective_to = year_end
            if emp.get("relieving_date"):
                rel_date = getdate(emp.relieving_date)
                if rel_date < getdate(year_start):
                    continue
                if rel_date < getdate(year_end):
                    effective_to = emp.relieving_date

            # Create standard Leave Policy Assignment document
            lpa = frappe.new_doc("Leave Policy Assignment")
            lpa.employee = emp.name
            lpa.leave_policy = policy_name
            lpa.effective_from = effective_from
            lpa.effective_to = effective_to
            lpa.carry_forward = carry_forward
            lpa.insert(ignore_permissions=True)

            # Submitting invokes Frappe HR's native grant_leave_alloc_for_employee()
            # which applies standard ERPNext calculations and creates Leave Allocations
            lpa.submit()
            frappe.db.commit()

            frappe.logger("access_custom").info(
                f"[Auto-Renew Leaves] Successfully renewed {lpa.name} for {emp.name} ({current_year}) with policy {policy_name}"
            )
        except Exception as e:
            frappe.db.rollback()
            frappe.log_error(
                title=f"Auto Renew Leave Policy Error: {emp.name}",
                message=f"Error renewing leaves for {emp.name} ({emp.employee_name}):\n{frappe.get_traceback()}"
            )
