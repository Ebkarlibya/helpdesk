import frappe
from frappe import _

from helpdesk.api.mobile.utils import (
    mobile_agent_only,
    mobile_auth_required,
    mobile_response,
    parse_mobile_payload,
)
from helpdesk.utils import StatusEnum, get_generic_agent_name, is_agent


@frappe.whitelist(methods=["POST"])
@mobile_auth_required
def get_lookups():
    """
    Returns dropdown reference lists in one API call.
    Accessible to both Agents and Customers.
    """
    try:
        parse_mobile_payload()
        _agent = is_agent()

        return mobile_response(200, data={
            "statuses":           _get_statuses(),
            "priorities":         _get_priorities(),
            "ticket_types":       _get_ticket_types(),
            "teams":              _get_teams() if _agent else [],
            "agents":             _get_agents() if _agent else [],
            "customers":          _get_customers() if _agent else [],
            "erp_sites":          _get_erp_sites(),
            "generic_agent_name": get_generic_agent_name(),
            "feedback_options":   _get_feedback_options(),
            "sla_priority_table": _get_sla_priority_table(),
        })

    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – get_lookups")
        return mobile_response(400, reason="Could not fetch lookup data")


@frappe.whitelist(methods=["POST"])
@mobile_agent_only
def get_agents():
    """Return list of active HD Agents only."""
    try:
        parse_mobile_payload()
        return mobile_response(200, data=_get_agents())
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – get_agents")
        return mobile_response(400, reason="Could not fetch agents")


@frappe.whitelist(methods=["POST"])
@mobile_agent_only
def get_customers():
    """Return HD Customers list."""
    try:
        parse_mobile_payload()
        return mobile_response(200, data=_get_customers())
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – get_customers")
        return mobile_response(400, reason="Could not fetch customers")


# ─────────────────────────────────────────────────────────────────────────────
# INTERNAL DATA FETCHERS
# ─────────────────────────────────────────────────────────────────────────────

def _get_statuses() -> list:
    """Return all ticket statuses from StatusEnum."""
    return [
        {"value": StatusEnum.new,                  "label": _("New")},
        {"value": StatusEnum.underReview,          "label": _("Under Review")},
        {"value": StatusEnum.awaitingCustomerInfo, "label": _("Awaiting Customer Info")},
        {"value": StatusEnum.customerResponded,    "label": _("Customer Responded")},
        {"value": StatusEnum.workInProgress,       "label": _("Work in Progress")},
        {"value": StatusEnum.nonSlaEval,           "label": _("Non-SLA – Transferred for Evaluation")},
        {"value": StatusEnum.transferredToProj,    "label": _("Transferred to Project Tracker")},
        {"value": StatusEnum.resolved,             "label": _("Resolved")},
        {"value": StatusEnum.closed,               "label": _("Closed")},
        {"value": StatusEnum.cancelled,            "label": _("Cancelled")},
    ]


def _get_priorities() -> list:
    return frappe.get_all(
        "HD Ticket Priority",
        fields=["name", "description", "integer_value"],
        order_by="integer_value asc",
    )


def _get_ticket_types() -> list:
    return frappe.get_all(
        "HD Ticket Type",
        fields=["name"],
        order_by="name asc",
    )


def _get_teams() -> list:
    teams = frappe.get_all(
        "HD Team",
        fields=["name"],
        order_by="name asc",
    )
    # Optionally enrich with member list
    for team in teams:
        team["members"] = frappe.get_all(
            "HD Team Member",
            filters={"parent": team["name"]},
            fields=["user"],
            pluck="user",
        )
    return teams


def _get_agents() -> list:
    agents = frappe.get_all(
        "HD Agent",
        filters={"is_active": True},
        fields=["name", "user", "agent_name"],
        order_by="agent_name asc",
    )
    enriched = []
    for a in agents:
        user_data = frappe.db.get_value(
            "User", a["user"],
            ["full_name", "user_image", "enabled"],
            as_dict=True,
        ) or {}
        if user_data.get("enabled"):
            enriched.append({
                "name":        a["name"],
                "email":       a["user"],
                "agent_name":  a.get("agent_name") or user_data.get("full_name", ""),
                "user_image":  user_data.get("user_image"),
            })
    return enriched


def _get_customers() -> list:
    return frappe.get_all(
        "HD Customer",
        fields=["name"],
        order_by="name asc",
    )


def _get_erp_sites() -> list:
    """Return ETMS ERP Sites if the doctype exists (optional addon)."""
    try:
        if frappe.db.exists("DocType", "ETMS ERP Site"):
            return frappe.get_all(
                "ETMS ERP Site",
                fields=["name"],
                order_by="name asc",
            )
    except Exception:
        pass
    return []


def _get_feedback_options() -> list:
    """Return customer feedback rating options (e.g. for ticket satisfaction rating)."""
    try:
        if frappe.db.exists("DocType", "HD Ticket Feedback Option"):
            return frappe.get_all(
                "HD Ticket Feedback Option",
                fields=["name", "rating", "label"],
                order_by="rating asc",
            )
    except Exception:
        pass
    return []


def _get_sla_priority_table() -> list:
    """Return SLA priorities definition matrix for mobile SLA popup."""
    return [
        {
            "priority": "P1",
            "label": _("حرجة - P1"),
            "response_time": _("30 دقيقة"),
            "resolution_time": _("4 ساعات"),
            "description": _("تعطل كامل للنظام، أو فشل في الوظائف الأساسية، أو مشاكل في سلامة البيانات."),
        },
        {
            "priority": "P2",
            "label": _("عالية - P2"),
            "response_time": _("ساعتان"),
            "resolution_time": _("8 ساعات"),
            "description": _("مشاكل رئيسية تؤثر على العمليات مثل تعطل سير العمل أو تدهور الأداء بشكل حاد."),
        },
        {
            "priority": "P3",
            "label": _("متوسطة - P3"),
            "response_time": _("4 ساعات"),
            "resolution_time": _("2 يوم عمل"),
            "description": _("أخطاء غير حرجة، مشاكل أداء متوسطة، أو تعديلات في التكوين."),
        },
        {
            "priority": "P4",
            "label": _("منخفضة - P4"),
            "response_time": _("يوم عمل واحد"),
            "resolution_time": _("5 - 7 أيام عمل"),
            "description": _("مشاكل تجميلية، استفسارات عامة، أو طلبات ميزات غير عاجلة."),
        },
    ]

