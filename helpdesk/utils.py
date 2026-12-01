import functools
import re
from typing import List

import frappe
from bs4 import BeautifulSoup
from frappe import _
from frappe.model.document import Document
from frappe.realtime import get_website_room
from frappe.utils.safe_exec import get_safe_globals
from frappe.utils.telemetry import capture as _capture
from pypika import Criterion


class StatusEnum:
    new = "New"
    underReview = "Under Review"
    awaitingCustomerInfo = "Awaiting Customer Info"
    customerResponded = "Customer Responded"
    workInProgress = "Work in Progress"
    nonSlaEval = "Non-SLA – Transferred for Evaluation"
    transferredToProj = "Transferred to Project Tracker"
    resolved = "Resolved"
    closed = "Closed"
    cancelled = "Cancelled"


def build_status_emoji(status: str):
    if status == StatusEnum.new:
        return f"{StatusEnum.new}"
        # return f"{StatusEnum.new} 📖"

    elif status == StatusEnum.underReview:
        return f"{StatusEnum.underReview}"
        # return f"{StatusEnum.underReview} 🔍"

    elif status == StatusEnum.awaitingCustomerInfo:
        return f"{StatusEnum.awaitingCustomerInfo}"
        # return f"{StatusEnum.awaitingCustomerInfo} ⭕️"

    elif status == StatusEnum.customerResponded:
        return f"{StatusEnum.customerResponded}"
        # return f"{StatusEnum.customerResponded} 🔅"

    elif status == StatusEnum.workInProgress:
        return f"{StatusEnum.workInProgress} ❇️"
        # return f"{StatusEnum.workInProgress}"

    elif status == StatusEnum.nonSlaEval:
        return f"{StatusEnum.nonSlaEval}"
        # return f"{StatusEnum.nonSlaEval} 🧾"

    elif status == StatusEnum.transferredToProj:
        return f"{StatusEnum.transferredToProj}"
        # return f"{StatusEnum.transferredToProj} 📊"

    elif status == StatusEnum.resolved:
        return f"{StatusEnum.resolved}"
        # return f"{StatusEnum.resolved} ↩️"

    elif status == StatusEnum.closed:
        return f"{StatusEnum.closed}"
        # return f"{StatusEnum.closed} 📕"

    elif status == StatusEnum.cancelled:
        return f"{StatusEnum.cancelled}"
        # return f"{StatusEnum.cancelled} 📕"


def build_rate_emoji_stars(rate: float):
    total_rate = 5

    user_rate = int(rate * 5)

    rate_stars = "⭐" * user_rate
    remaining_stars = "-" * (total_rate - user_rate)

    return f"{rate_stars} {remaining_stars}"


def check_permissions(doctype, parent):
    user = frappe.session.user

    permissions = ("select", "read")
    has_select_permission, has_read_permission = [
        frappe.has_permission(doctype, perm, user=user, parent_doctype=parent)
        for perm in permissions
    ]

    if not has_select_permission and not has_read_permission:
        frappe.throw(f"Insufficient Permission for {doctype}", frappe.PermissionError)


def is_admin(user: str = None) -> bool:
    """
    Check whether `user` is an admin

    :param user: User to check against, defaults to current user
    :return: Whether `user` is an admin
    """
    user = user or frappe.session.user
    return user == "Administrator"


def is_agent(user: str = None) -> bool:
    """
    Check whether `user` is an agent

    :param user: User to check against, defaults to current user
    :return: Whether `user` is an agent
    """
    user = user or frappe.session.user
    return (
        is_admin(user)
        or "Agent Manager" in frappe.get_roles(user)
        or "Agent" in frappe.get_roles(user)
    )


def publish_event(event: str, data: dict, user: str = None):
    """
    Publish `event` to a room with `data`

    :param event: Event name. Example: "refetch_resource"
    :param data: Data to be sent with the event
    :param user: User to send the event to, defaults to current user
    """
    room = get_website_room()
    user = user or frappe.session.user
    frappe.publish_realtime(
        event, message=data, room=room, after_commit=True, user=user
    )


def refetch_resource(key: str | List[str], user=None):
    event = "refetch_resource"
    data = {"cache_key": key}
    publish_event(event, data, user=user)


def capture_event(event: str):
    return _capture(event, "helpdesk")


def get_customer(contact: str) -> tuple[str]:
    """
    Get `Customer` from `Contact`

    :param contact: Contact which belongs to a customer
    :return: Customer `name` if available
    """
    QBDynamicLink = frappe.qb.DocType("Dynamic Link")
    QBContact = frappe.qb.DocType("Contact")
    conditions = [QBDynamicLink.parent == contact, QBContact.email_id == contact]
    return [
        i[0]
        for i in (
            frappe.qb.from_(QBDynamicLink)
            .select(QBDynamicLink.link_name)
            .where(QBDynamicLink.parentfield == "links")
            .where(QBDynamicLink.parenttype == "Contact")
            .where(QBDynamicLink.link_doctype == "HD Customer")
            .join(QBContact)
            .on(QBDynamicLink.parent == QBContact.name)
            .where(Criterion.any(conditions))
            .run()
        )
    ]


def extract_mentions(html):
    if not html:
        return []
    soup = BeautifulSoup(html, "html.parser")
    mentions = []
    for d in soup.find_all("span", attrs={"data-type": "mention"}):
        mentions.append(
            frappe._dict(full_name=d.get("data-label"), email=d.get("data-id"))
        )
    return mentions


def alphanumeric_to_int(s: str) -> int | None:
    """
    Get int from alphanumeric string, using regex
    String example: "foo-123" -> 123


    :param s: Alphanumeric string to be searched for
    :return: Integer if a number is found
    """
    s = re.search(r"\d+", s)

    if not s:
        return

    return int(s.group(0))


def get_context(d: Document) -> dict:
    """
    Get safe context for `safe_eval`

    :param doc: `Document` to add in context
    :return: Context with `doc` and safe variables
    """
    utils = get_safe_globals().get("frappe").get("utils")
    return {
        "doc": d.as_dict(),
        "frappe": frappe._dict(utils=utils),
    }


def agent_only(fn):
    """Decorator to validate if user is an agent."""

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_agent():
            frappe.throw(
                msg=_("You are not permitted to access this resource."),
                title=_("Not Allowed"),
                exc=frappe.PermissionError,
            )

        return fn(*args, **kwargs)

    return wrapper


def get_generic_agent_name() -> str:
    """
    Returns the generic agent name configured in HD Settings for customer-facing display.
    Falls back to 'فريق الدعم' if not configured or field does not exist yet.
    """
    try:
        meta = frappe.get_meta("HD Settings")
        if meta.has_field("generic_agent_name"):
            val = frappe.db.get_single_value("HD Settings", "generic_agent_name")
            if val and str(val).strip():
                return str(val).strip()
    except Exception:
        pass
    return "فريق الدعم"
