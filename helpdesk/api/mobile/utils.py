import json
import functools

import frappe
from frappe import _

from helpdesk.utils import is_agent


def mobile_response(
    status: int, data=None, info: str = None, reason: str = None
) -> dict:
    """
    Build a uniform response envelope for STAFF Link mobile clients.
    Success  → {"status": 200, "data": <payload>}
    Error    → {"status": 4xx, "reason": "<translated message>"}
    """
    if reason:
        reason = _(reason)

    if status == 200:
        resp = {"status": status}
        if data is not None:
            resp["data"] = data
        if info is not None:
            resp["info"] = info
        return resp
    else:
        resp = {"status": status}
        if data is not None:
            resp["data"] = data
        if reason is not None:
            resp["reason"] = reason
        return resp


def parse_mobile_payload():
    """
    If the client sent a JSON-serialised ``json_data`` field (multipart),
    expand it into frappe.form_dict so callers can read keys directly.
    Works with both string-encoded JSON and already-parsed dicts.
    """
    raw = frappe.form_dict.get("json_data")
    if raw is None:
        return

    if isinstance(raw, str):
        parsed = json.loads(raw)
    elif isinstance(raw, dict):
        parsed = raw
    else:
        return

    for k, v in parsed.items():
        frappe.form_dict[k] = v

    del frappe.form_dict["json_data"]


def save_request_files(
    attached_to_doctype: str,
    attached_to_name: str,
    attached_to_field: str = None,
    is_private: int = 1,
) -> list:
    """
    Persist every file in frappe.request.files["files"] as a Frappe File doc
    linked to the given doctype/name.  Returns a list of saved File docs.
    """
    try:
        uploaded = frappe.request.files.getlist("files")
        saved = []
        for f in uploaded:
            content = f.stream.read()
            file_doc = frappe.get_doc(
                {
                    "doctype": "File",
                    "attached_to_doctype": attached_to_doctype,
                    "attached_to_name": attached_to_name,
                    "attached_to_field": attached_to_field,
                    "file_name": f.filename,
                    "is_private": is_private,
                    "content": content,
                }
            )
            file_doc.insert(ignore_permissions=True)
            saved.append(file_doc)
        return saved
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – save_request_files")
        return []


def mobile_auth_required(fn):
    """
    Decorator: ensures caller is an authenticated user (not Guest).
    Allows both HD Agents and Customers.
    """

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if not frappe.session.user or frappe.session.user == "Guest":
            return mobile_response(401, reason="Authentication required")
        return fn(*args, **kwargs)

    return wrapper


def mobile_agent_only(fn):
    """
    Decorator: reject non-agent callers with a clear 403 mobile_response.
    Uses helpdesk.utils.is_agent() which checks roles + HD Agent doctype.
    """

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_agent():
            return mobile_response(
                403, reason="Access denied: User is not an active HD Agent"
            )
        return fn(*args, **kwargs)

    return wrapper


def get_offset(page: int = 1, page_size: int = 20) -> int:
    if page < 1:
        page = 1
    return (page - 1) * page_size


def send_agent_notification(
    for_user: str, ticket_name: str, ticket_subject: str, notif_type: str = "Assignment"
):
    """
    Insert a Notification Log record.
    SLM's after_insert hook (etms_stuff_link_manager.events.notification_log.after_insert)
    will pick it up automatically and send the FCM push notification — no SLM import needed.
    """
    if not for_user or for_user == frappe.session.user:
        return
    try:
        frappe.get_doc(
            {
                "doctype": "Notification Log",
                "for_user": for_user,
                "from_user": frappe.session.user,
                "type": "Alert",
                "document_type": "HD Ticket",
                "document_name": ticket_name,
                "subject": f"[{notif_type}] تذكرة #{ticket_name}: {ticket_subject}",
            }
        ).insert(ignore_permissions=True)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – send_agent_notification")
