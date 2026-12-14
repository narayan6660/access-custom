# Copyright (c) 2026, ACCESS Health and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime

class VideoLibraryItem(Document):
    def validate(self):
        if not self.video_url:
            frappe.throw("Video Link is required.")
        self.video_url = self.video_url.strip()


@frappe.whitelist()
def get_video_player_url(video_name):
    """Return the video URL to authorized readers so the embedded player works even when video_url is permlevel-restricted."""
    if not video_name or not frappe.db.exists("Video Library Item", video_name):
        return {"video_url": ""}
    if not frappe.has_permission("Video Library Item", "read", video_name):
        frappe.throw(frappe._("Not permitted"), frappe.PermissionError)
    return {"video_url": (frappe.db.get_value("Video Library Item", video_name, "video_url") or "").strip()}

@frappe.whitelist()
def update_watch_playback_progress(video_name, current_time_sec=0, duration_sec=0):
    """
    Records exact playback seconds & percentage from the video player.
    Marks Completed only when progress reaches 90% or higher!
    """
    user = frappe.session.user
    if user == "Guest":
        return {"status": "ignored"}

    emp = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, ["name", "employee_name", "company"], as_dict=True)
    if not emp and user != "Administrator":
        emp = frappe.db.get_value("Employee", {"company_email": user, "status": "Active"}, ["name", "employee_name", "company"], as_dict=True)

    if not emp:
        return {"status": "no_employee"}

    current_time_sec = float(current_time_sec or 0)
    duration_sec = float(duration_sec or 0)

    pct = 0.0
    if duration_sec > 0:
        pct = round((current_time_sec / duration_sec) * 100, 1)
        if pct > 100.0:
            pct = 100.0

    # Status: Completed only if 90%+ watched
    status = "Completed" if pct >= 90.0 else "In Progress"

    # Format minutes display
    mins_watched = f"{int(current_time_sec // 60)}:{int(current_time_sec % 60):02d} mins" if current_time_sec > 0 else "0 mins"
    total_dur_str = f"{int(duration_sec // 60)}:{int(duration_sec % 60):02d} mins" if duration_sec > 0 else ""

    video_doc = frappe.get_doc("Video Library Item", video_name)

    existing = frappe.db.get_value(
        "Employee Video Progress",
        {"employee": emp.name, "video": video_name},
        ["name", "progress_pct", "status"],
        as_dict=True
    )

    if existing:
        # Don't downgrade from Completed if already completed
        final_status = "Completed" if (existing.status == "Completed" or status == "Completed") else "In Progress"
        max_pct = max(float(existing.progress_pct or 0), pct)

        frappe.db.set_value("Employee Video Progress", existing.name, {
            "progress_pct": max_pct,
            "time_watched": mins_watched,
            "video_duration": total_dur_str,
            "status": final_status,
            "watched_on": now_datetime()
        })
        frappe.db.commit()
        return {"status": final_status, "progress_pct": max_pct, "time_watched": mins_watched}
    else:
        doc = frappe.get_doc({
            "doctype": "Employee Video Progress",
            "employee": emp.name,
            "employee_name": emp.employee_name,
            "user": user,
            "video": video_name,
            "video_title": video_doc.title,
            "category": video_doc.category,
            "progress_pct": pct,
            "time_watched": mins_watched,
            "video_duration": total_dur_str,
            "status": status,
            "watched_on": now_datetime()
        })
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        return {"status": status, "progress_pct": pct, "time_watched": mins_watched}
