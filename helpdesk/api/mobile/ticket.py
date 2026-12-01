
import frappe
from frappe import _
from frappe.desk.form.assign_to import add as frappe_assign
from frappe.utils import strip_html

from helpdesk.api.mobile.utils import (
    get_offset,
    mobile_agent_only,
    mobile_auth_required,
    mobile_response,
    parse_mobile_payload,
    save_request_files,
    send_agent_notification,
)
from helpdesk.utils import (
    StatusEnum,
    get_customer,
    get_generic_agent_name,
    is_agent,
)



@frappe.whitelist(methods=["POST"])
@mobile_agent_only
def get_entries():
    """
    Returns a paginated, filterable list of HD Tickets for HD AGENTS ONLY.
    Non-agent users are strictly rejected with 403.
    Customers must use get_customer_tickets() which enforces strict customer data isolation.

    Request body (json_data):
        page         int   default 1
        page_size    int   default 20
        filters:
            term            str   free-text search (name, subject, description)
            status          str   HD Ticket status
            statuses        list  multiple HD Ticket statuses
            priority        str   HD Ticket Priority name
            ticket_type     str   HD Ticket Type name
            agent_group     str   HD Team name (agent only)
            customer        str   HD Customer name (agent only)
            erp_site        str   ETMS ERP Site name (ehda_etms_erp_site)
            last_reply_by   str   "Customer" or "Support"
            from_date       str   creation date >= from_date
            to_date         str   creation date <= to_date
            assigned_to_me  bool  only tickets assigned to current agent
            unassigned      bool  only tickets with no agent assigned

    Returns: {"status": 200, "data": {items: [...], total_count: int, summary: {...}}}
    """
    try:
        parse_mobile_payload()
        fd = frappe.form_dict

        user = frappe.session.user
        if not is_agent(user):
            return mobile_response(403, reason="Access denied: User is not an active HD Agent")

        page       = int(fd.get("page", 1))
        page_size  = int(fd.get("page_size", 20))
        offset     = get_offset(page, page_size)
        filters_in = fd.get("filters", {})
        if isinstance(filters_in, str):
            import json
            filters_in = json.loads(filters_in)

        cond = {}

        if filters_in.get("statuses") and isinstance(filters_in["statuses"], (list, tuple)):
            cond["status"] = ["in", filters_in["statuses"]]
        elif filters_in.get("status"):
            cond["status"] = filters_in["status"]

        if filters_in.get("priority"):
            cond["priority"] = filters_in["priority"]
        if filters_in.get("ticket_type"):
            cond["ticket_type"] = filters_in["ticket_type"]
        if filters_in.get("erp_site"):
            cond["ehda_etms_erp_site"] = filters_in["erp_site"]

        if filters_in.get("last_reply_by"):
            lrb = filters_in["last_reply_by"]
            if lrb in ("Support", "Agent"):
                cond["last_replay_by"] = "Agent"
            elif lrb == "Customer":
                cond["last_replay_by"] = "Customer"

        if filters_in.get("from_date") and filters_in.get("to_date"):
            cond["creation"] = ["between", [filters_in["from_date"], filters_in["to_date"]]]
        elif filters_in.get("from_date"):
            cond["creation"] = [">=", filters_in["from_date"]]
        elif filters_in.get("to_date"):
            cond["creation"] = ["<=", filters_in["to_date"]]

        # Agent-specific filters
        if filters_in.get("agent_group"):
            cond["agent_group"] = filters_in["agent_group"]
        if filters_in.get("customer"):
            cond["customer"] = filters_in["customer"]

        if filters_in.get("assigned_to_me"):
            assigned_names = frappe.get_list(
                "ToDo",
                filters={
                    "reference_type": "HD Ticket",
                    "allocated_to": user,
                    "status": "Open",
                },
                pluck="reference_name",
            )
            cond["name"] = ["in", assigned_names or ["__NONE__"]]

        if filters_in.get("unassigned"):
            cond["_assign"] = ["is", "not set"]

        # Free-text search
        or_filters = []
        term = filters_in.get("term")
        if term:
            or_filters = [
                ["name",        "like", f"%{term}%"],
                ["subject",     "like", f"%{term}%"],
                ["description", "like", f"%{term}%"],
            ]

        fields = [
            "name", "subject", "status", "priority", "ticket_type",
            "agent_group", "customer", "raised_by", "creation", "modified",
            "response_by", "resolution_by", "last_replay_by",
            "ehda_etms_erp_site", "ehda_non_sla_form", "ehda_detailed_status",
            "_assign",
        ]

        safe_fields = []
        meta = frappe.get_meta("HD Ticket")
        meta_field_names = [f.fieldname for f in meta.fields] + [
            "name", "creation", "modified", "owner", "_assign"
        ]
        for f in fields:
            if f in meta_field_names:
                safe_fields.append(f)

        get_list_kwargs = dict(
            doctype="HD Ticket",
            fields=safe_fields,
            filters=cond,
            order_by="modified desc",
            start=offset,
            page_length=page_size,
        )
        if or_filters:
            get_list_kwargs["or_filters"] = or_filters

        tickets = frappe.get_list(**get_list_kwargs)
        total_count = frappe.db.count("HD Ticket", filters=cond)

        # Batch fetch latest communications for preview snippets using frappe.get_list (applies permissions)
        t_names = [t["name"] for t in tickets] if tickets else []
        latest_comms = _get_latest_communications(t_names)

        for t in tickets:
            t["assignments"] = _get_ticket_assignments(t["name"])
            t["attachments_count"] = frappe.db.count(
                "File",
                {"attached_to_doctype": "HD Ticket", "attached_to_name": t["name"]}
            )

            comm = latest_comms.get(t["name"])
            if comm:
                content_clean = strip_html(comm.get("content") or "").strip()
                if len(content_clean) > 140:
                    content_clean = content_clean[:137] + "..."
                t["last_reply_preview"] = content_clean
                t["last_reply_sender"]  = comm.get("sender")
                t["last_reply_time"]    = comm.get("creation")
            else:
                t["last_reply_preview"] = None
                t["last_reply_sender"]  = None
                t["last_reply_time"]    = None

        summary = _get_ticket_summary(user, agent_mode=True)

        return mobile_response(200, data={
            "items": tickets,
            "total_count": total_count,
            "summary": summary,
        })

    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – get_entries")
        return mobile_response(400, reason="Could not fetch tickets")


@frappe.whitelist(methods=["POST"])
@mobile_auth_required
def get_customer_tickets():
    """
    Explicit endpoint for customer mobile app:
    Returns ONLY the current customer's tickets list with strict permission scoping.
    Non-agents can NEVER see tickets belonging to other customers or companies.
    """
    try:
        parse_mobile_payload()
        fd = frappe.form_dict

        user = frappe.session.user
        if not user or user == "Guest":
            return mobile_response(401, reason="Authentication required")

        page       = int(fd.get("page", 1))
        page_size  = int(fd.get("page_size", 20))
        offset     = get_offset(page, page_size)
        filters_in = fd.get("filters", {})
        if isinstance(filters_in, str):
            import json
            filters_in = json.loads(filters_in)

        cond = {}

        if filters_in.get("statuses") and isinstance(filters_in["statuses"], (list, tuple)):
            cond["status"] = ["in", filters_in["statuses"]]
        elif filters_in.get("status"):
            cond["status"] = filters_in["status"]

        if filters_in.get("priority"):
            cond["priority"] = filters_in["priority"]
        if filters_in.get("ticket_type"):
            cond["ticket_type"] = filters_in["ticket_type"]
        if filters_in.get("erp_site"):
            cond["ehda_etms_erp_site"] = filters_in["erp_site"]

        if filters_in.get("last_reply_by"):
            lrb = filters_in["last_reply_by"]
            if lrb in ("Support", "Agent"):
                cond["last_replay_by"] = "Agent"
            elif lrb == "Customer":
                cond["last_replay_by"] = "Customer"

        if filters_in.get("from_date") and filters_in.get("to_date"):
            cond["creation"] = ["between", [filters_in["from_date"], filters_in["to_date"]]]
        elif filters_in.get("from_date"):
            cond["creation"] = [">=", filters_in["from_date"]]
        elif filters_in.get("to_date"):
            cond["creation"] = ["<=", filters_in["to_date"]]

        # Free-text search
        or_filters = []
        term = filters_in.get("term")
        if term:
            or_filters = [
                ["name",        "like", f"%{term}%"],
                ["subject",     "like", f"%{term}%"],
                ["description", "like", f"%{term}%"],
            ]

        fields = [
            "name", "subject", "status", "priority", "ticket_type",
            "customer", "raised_by", "creation", "modified",
            "response_by", "resolution_by", "last_replay_by",
            "ehda_etms_erp_site", "ehda_non_sla_form", "ehda_detailed_status",
        ]

        safe_fields = []
        meta = frappe.get_meta("HD Ticket")
        meta_field_names = [f.fieldname for f in meta.fields] + [
            "name", "creation", "modified", "owner"
        ]
        for f in fields:
            if f in meta_field_names:
                safe_fields.append(f)

        # STRICT CUSTOMER SCOPING:
        # DatabaseQuery automatically executes permission_query for non-agents
        from frappe.model.db_query import DatabaseQuery
        dq = DatabaseQuery("HD Ticket")
        get_list_kwargs = dict(
            fields=safe_fields,
            filters=cond,
            order_by="modified desc",
            limit_start=offset,
            limit_page_length=page_size,
        )
        if or_filters:
            get_list_kwargs["or_filters"] = or_filters

        raw_tickets = dq.execute(**get_list_kwargs)

        # Extra defense-in-depth: enforce customer ownership verification
        tickets = [t for t in raw_tickets if _is_ticket_owned_by_customer(t, user)]

        # Total count strictly scoped to customer permissions
        count_kwargs = dict(fields=["name"], filters=cond, limit_page_length=0)
        if or_filters:
            count_kwargs["or_filters"] = or_filters
        total_count = len(dq.execute(**count_kwargs))

        t_names = [t["name"] for t in tickets] if tickets else []
        latest_comms = _get_latest_communications(t_names)

        generic_name = get_generic_agent_name()

        for t in tickets:
            t["assignments"] = []
            t["_assign"] = None
            t["attachments_count"] = frappe.db.count(
                "File",
                {"attached_to_doctype": "HD Ticket", "attached_to_name": t["name"]}
            )

            comm = latest_comms.get(t["name"])
            if comm:
                content_clean = strip_html(comm.get("content") or "").strip()
                if len(content_clean) > 140:
                    content_clean = content_clean[:137] + "..."
                sender_name = comm.get("sender")
                if is_agent(sender_name):
                    sender_name = generic_name
                t["last_reply_preview"] = content_clean
                t["last_reply_sender"]  = sender_name
                t["last_reply_time"]    = comm.get("creation")
            else:
                t["last_reply_preview"] = None
                t["last_reply_sender"]  = None
                t["last_reply_time"]    = None

        summary = _get_ticket_summary(user, agent_mode=False)

        return mobile_response(200, data={
            "items": tickets,
            "total_count": total_count,
            "summary": summary,
        })

    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – get_customer_tickets")
        return mobile_response(400, reason="Could not fetch customer tickets")



@frappe.whitelist(methods=["POST"])
@mobile_auth_required
def get_entry():
    """
    Returns ticket details for mobile view.
    - If user is an HD Agent: returns full details including internal comments and assignments.
    - If user is a Customer: verifies ownership, hides internal comments/assignments,
      and masks agent identities with the generic support name from HD Settings.

    Request body (json_data):
        name  str  (required) ticket ID, e.g. "HD-TICKET-00001"
    """
    try:
        parse_mobile_payload()
        name = frappe.form_dict.get("name")
        if not name:
            return mobile_response(400, reason="Ticket name is required")

        if not frappe.db.exists("HD Ticket", name):
            return mobile_response(404, reason=f"Ticket {name} not found")

        user = frappe.session.user
        _agent = is_agent(user)

        ticket = frappe.get_doc("HD Ticket", name).as_dict()

        if not _agent:
            if not _is_ticket_owned_by_customer(ticket, user):
                return mobile_response(403, reason="Permission denied: You can only view your own tickets")

        contact_info = {}
        if ticket.get("contact"):
            contact_info = frappe.db.get_value(
                "Contact",
                ticket["contact"],
                ["name", "email_id", "mobile_no", "phone", "company_name", "image"],
                as_dict=True,
            ) or {}
        if not contact_info:
            contact_info = {
                "email_id": ticket.get("raised_by"),
                "name": (ticket.get("raised_by") or "").split("@")[0],
            }

        sla_info = {}
        if ticket.get("sla"):
            sla_info = frappe.db.get_value(
                "HD Service Level Agreement",
                ticket["sla"],
                ["name", "description"],
                as_dict=True,
            ) or {}
            sla_info["response_by"]   = ticket.get("response_by")
            sla_info["resolution_by"] = ticket.get("resolution_by")

        non_sla_details = {}
        if ticket.get("ehda_non_sla_form"):
            non_sla_details = frappe.db.get_value(
                "Non-SLA Request Evaluation Form",
                ticket["ehda_non_sla_form"],
                ["name", "workflow_state", "related_project"],
                as_dict=True,
            ) or {}

        contact_email = contact_info.get("email_id")
        communications = _get_communications(
            name,
            is_customer_view=not _agent,
            ticket_raised_by=ticket.get("raised_by"),
            ticket_contact_email=contact_email,
        )

        comments = _get_comments(name) if _agent else []

        attachments = frappe.get_list(
            "File",
            filters={"attached_to_doctype": "HD Ticket", "attached_to_name": name},
            fields=["name", "file_name", "file_url", "creation"],
        )

        assignments = _get_ticket_assignments(name) if _agent else []

        if not _agent:
            ticket["_assign"] = None

        return mobile_response(200, data={
            **ticket,
            "contact_info":    contact_info,
            "sla_info":        sla_info,
            "non_sla_details": non_sla_details,
            "communications":  communications,
            "comments":        comments,
            "attachments":     attachments,
            "assignments":     assignments,
        })

    except frappe.PermissionError:
        return mobile_response(403, reason="Permission denied for this ticket")
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – get_entry")
        return mobile_response(400, reason="Could not fetch ticket details")



@frappe.whitelist(methods=["POST"])
@mobile_auth_required
def create_ticket():
    """
    Create a new HD Ticket from the mobile app (Agent or Customer).
    - If customer: raised_by is set to session user, customer is auto-linked,
      and ticket is marked via_customer_portal = True.
    - If agent: can set customer, assignees, and ticket properties.

    Request body (json_data):
        subject         str  required
        description     str  optional
        customer        str  optional (HD Customer name)
        raised_by       str  optional (reporter email, agent only)
        priority        str  optional (HD Ticket Priority name)
        ticket_type     str  optional (HD Ticket Type name)
        agent_group     str  optional (HD Team name)
        ehda_etms_erp_site  str  optional
        assignees       list optional (agent only)

    Multipart files: field name "files"
    """
    try:
        parse_mobile_payload()
        fd = frappe.form_dict

        subject = fd.get("subject")
        if not subject:
            return mobile_response(400, reason="Subject is required")

        user = frappe.session.user
        _agent = is_agent(user)

        doc_data = {
            "doctype":               "HD Ticket",
            "subject":               subject,
            "description":           fd.get("description", ""),
            "via_customer_portal":   not _agent,
        }

        if _agent:
            doc_data["raised_by"] = fd.get("raised_by") or user
            if fd.get("customer") and frappe.db.has_column("HD Ticket", "customer"):
                doc_data["customer"] = fd.get("customer")
        else:
            doc_data["raised_by"] = user
            cust_list = get_customer(user)
            if cust_list and frappe.db.has_column("HD Ticket", "customer"):
                doc_data["customer"] = cust_list[0]

        optional_fields = {
            "priority":            "priority",
            "ticket_type":         "ticket_type",
            "agent_group":         "agent_group",
            "ehda_etms_erp_site":  "ehda_etms_erp_site",
        }
        for form_key, doc_key in optional_fields.items():
            val = fd.get(form_key)
            if val and frappe.db.has_column("HD Ticket", doc_key):
                doc_data[doc_key] = val

        ticket = frappe.get_doc(doc_data)
        ticket.insert()

        save_request_files("HD Ticket", ticket.name)

        if _agent:
            assignees = fd.get("assignees") or []
            if isinstance(assignees, str):
                import json
                assignees = json.loads(assignees)
            for agent_email in assignees:
                if frappe.db.exists("HD Agent", agent_email):
                    ticket.assign_agent(agent_email)

        frappe.db.commit()

        return mobile_response(200, data=ticket.as_dict())

    except frappe.ValidationError as e:
        return mobile_response(400, reason=str(e))
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – create_ticket")
        return mobile_response(400, reason="Could not create ticket")



@frappe.whitelist(methods=["POST"])
@mobile_agent_only
def update_ticket():
    """
    Update writable fields on an existing HD Ticket (status, priority, team, etc.).
    Agent only.
    """
    try:
        parse_mobile_payload()
        fd = frappe.form_dict

        name = fd.get("name")
        if not name:
            return mobile_response(400, reason="Ticket name is required")

        if not frappe.db.exists("HD Ticket", name):
            return mobile_response(404, reason=f"Ticket {name} not found")

        frappe.has_permission("HD Ticket", "write", doc=name, throw=True)

        ticket = frappe.get_doc("HD Ticket", name)

        updatable = ["status", "priority", "ticket_type", "agent_group",
                     "description", "ehda_etms_erp_site"]
        for field in updatable:
            val = fd.get(field)
            if val is not None and frappe.db.has_column("HD Ticket", field):
                setattr(ticket, field, val)

        ticket.save()
        frappe.db.commit()

        return mobile_response(200, data=ticket.as_dict())

    except frappe.ValidationError as e:
        return mobile_response(400, reason=str(e))
    except frappe.PermissionError:
        return mobile_response(403, reason="Permission denied to update this ticket")
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – update_ticket")
        return mobile_response(400, reason="Could not update ticket")



@frappe.whitelist(methods=["POST"])
@mobile_auth_required
def reply_ticket():
    """
    Send a reply to a ticket from mobile.
    - If agent: calls ticket.reply_via_agent() (creates Communication, sends email, updates status).
    - If customer: creates incoming Communication, updates status to Customer Responded,
      and notifies assigned agents via FCM.

    Request body (json_data):
        ticket_name        str  required
        message            str  required
        include_signature  bool optional default True (agent only)

    Multipart files: field name "files"
    """
    try:
        parse_mobile_payload()
        fd = frappe.form_dict

        ticket_name = fd.get("ticket_name")
        message     = fd.get("message")

        if not ticket_name:
            return mobile_response(400, reason="ticket_name is required")
        if not message:
            return mobile_response(400, reason="message is required")

        if not frappe.db.exists("HD Ticket", ticket_name):
            return mobile_response(404, reason=f"Ticket {ticket_name} not found")

        user = frappe.session.user
        _agent = is_agent(user)

        ticket = frappe.get_doc("HD Ticket", ticket_name)

        if not _agent:
            # Verify customer ownership
            if not _is_ticket_owned_by_customer(ticket, user):
                return mobile_response(403, reason="Permission denied: You can only reply to your own tickets")

            # Save uploaded files
            saved_files = save_request_files("HD Ticket", ticket_name)

            # Customer reply creates incoming communication
            comm = frappe.get_doc({
                "doctype":              "Communication",
                "communication_type":   "Communication",
                "communication_medium": "Email",
                "content":              message,
                "sender":               user,
                "reference_doctype":    "HD Ticket",
                "reference_name":       ticket_name,
                "sent_or_received":     "Received",
                "status":               "Linked",
                "subject":              f"Re: {ticket.subject} (#{ticket.name})",
            })
            comm.insert(ignore_permissions=True)

            for f in saved_files:
                f.attached_to_name = comm.name
                f.attached_to_doctype = "Communication"
                f.save(ignore_permissions=True)

            ticket.status = StatusEnum.customerResponded
            ticket.last_replay_by = "Customer"
            ticket.save(ignore_permissions=True)
            frappe.db.commit()

            # Notify assigned agents about the customer's response
            assigned_agents = ticket.get_assigned_agents() or []
            for agent_doc in assigned_agents:
                send_agent_notification(
                    for_user=agent_doc.user,
                    ticket_name=ticket.name,
                    ticket_subject=ticket.subject,
                    notif_type="Customer Response",
                )

            return mobile_response(200, data={"ticket_name": ticket_name})

        # AGENT REPLY
        frappe.has_permission("HD Ticket", "write", doc=ticket_name, throw=True)

        include_signature = str(fd.get("include_signature", "true")).lower() != "false"
        final_message = message
        if include_signature:
            sig = frappe.db.get_value("User", user, "email_signature")
            if sig and sig.strip() and sig not in message:
                final_message = f"{message}<br><br>{sig}"

        saved_files = save_request_files("HD Ticket", ticket_name)
        attachment_names = [f.name for f in saved_files]

        ticket.reply_via_agent(
            final_message,
            to=ticket.raised_by,
            attachments=attachment_names,
        )
        frappe.db.commit()

        return mobile_response(200, data={"ticket_name": ticket_name})

    except frappe.PermissionError:
        return mobile_response(403, reason="Permission denied for this ticket")
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – reply_ticket")
        return mobile_response(400, reason="Could not send reply")

@frappe.whitelist(methods=["POST"])
@mobile_agent_only
def add_comment():
    """
    Add a private internal comment visible only to agents.
    Agents only.
    """
    try:
        parse_mobile_payload()
        fd = frappe.form_dict

        ticket_name = fd.get("ticket_name")
        content     = fd.get("content")

        if not ticket_name:
            return mobile_response(400, reason="ticket_name is required")
        if not content:
            return mobile_response(400, reason="content is required")

        if not frappe.db.exists("HD Ticket", ticket_name):
            return mobile_response(404, reason=f"Ticket {ticket_name} not found")

        frappe.has_permission("HD Ticket", "write", doc=ticket_name, throw=True)

        ticket = frappe.get_doc("HD Ticket", ticket_name)

        saved_files = save_request_files("HD Ticket", ticket_name)
        attachment_urls = [{"file_url": f.file_url} for f in saved_files]

        ticket.new_comment(content, attachments=attachment_urls)
        frappe.db.commit()

        comment_name = frappe.db.get_value(
            "HD Ticket Comment",
            {"reference_ticket": ticket_name, "commented_by": frappe.session.user},
            "name",
            order_by="creation desc",
        )

        return mobile_response(200, data={"comment_name": comment_name})

    except frappe.PermissionError:
        return mobile_response(403, reason="Permission denied for this ticket")
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – add_comment")
        return mobile_response(400, reason="Could not add comment")


# ─────────────────────────────────────────────────────────────────────────────
# 7. ASSIGN TICKET (AGENT ONLY)
# ─────────────────────────────────────────────────────────────────────────────

@frappe.whitelist(methods=["POST"])
@mobile_agent_only
def assign_ticket():
    """
    Assign an HD Ticket to an agent. Agents only.
    """
    try:
        parse_mobile_payload()
        fd = frappe.form_dict

        ticket_name = fd.get("ticket_name")
        agent_email = fd.get("agent_email") or frappe.session.user

        if not ticket_name:
            return mobile_response(400, reason="ticket_name is required")

        if not frappe.db.exists("HD Ticket", ticket_name):
            return mobile_response(404, reason=f"Ticket {ticket_name} not found")

        if not frappe.db.exists("HD Agent", agent_email):
            return mobile_response(400, reason=f"{agent_email} is not a registered HD Agent")

        frappe.has_permission("HD Ticket", "write", doc=ticket_name, throw=True)

        ticket = frappe.get_doc("HD Ticket", ticket_name)
        ticket.assign_agent(agent_email)
        frappe.db.commit()

        send_agent_notification(agent_email, ticket_name, ticket.subject, "Assignment")

        return mobile_response(200, data={"assigned_to": agent_email})

    except frappe.PermissionError:
        return mobile_response(403, reason="Permission denied for this ticket")
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – assign_ticket")
        return mobile_response(400, reason="Could not assign ticket")



@frappe.whitelist(methods=["POST"])
@mobile_auth_required
def close_ticket_with_feedback():
    """
    Close/resolve a ticket and record customer rating & feedback.
    Matches the close confirmation & feedback modal in support-teicket.svg.

    Request body (json_data):
        ticket_name      str   (required) Ticket ID, e.g. "HD-TICKET-00001"
        rating           float (optional) 1 to 5 stars
        feedback_option  str   (optional) Link to HD Ticket Feedback Option
        feedback_extra   str   (optional) Additional feedback notes / comments
        status           str   (optional) "Resolved" or "Closed" (default: "Resolved")
    """
    try:
        parse_mobile_payload()
        fd = frappe.form_dict

        ticket_name = fd.get("ticket_name")
        if not ticket_name:
            return mobile_response(400, reason="ticket_name is required")

        if not frappe.db.exists("HD Ticket", ticket_name):
            return mobile_response(404, reason=f"Ticket {ticket_name} not found")

        user = frappe.session.user
        _agent = is_agent(user)

        ticket = frappe.get_doc("HD Ticket", ticket_name)

        if not _agent:
            if not _is_ticket_owned_by_customer(ticket.as_dict(), user):
                return mobile_response(403, reason="Permission denied: You can only close your own tickets")

        target_status = fd.get("status") or StatusEnum.resolved
        if target_status not in (StatusEnum.resolved, StatusEnum.closed):
            target_status = StatusEnum.resolved

        ticket.status = target_status

        # Rating (normalize 1-5 scale to 0.2-1.0 if needed, or save raw)
        rating = fd.get("rating")
        if rating is not None:
            try:
                r_val = float(rating)
                if r_val > 1.0:
                    r_val = r_val / 5.0
                ticket.feedback_rating = r_val
            except (ValueError, TypeError):
                pass

        # Feedback option
        feedback_option = fd.get("feedback_option")
        if feedback_option and frappe.db.exists("HD Ticket Feedback Option", feedback_option):
            ticket.feedback = feedback_option

        # Feedback extra notes
        feedback_extra = fd.get("feedback_extra")
        if feedback_extra:
            ticket.feedback_extra = feedback_extra

        ticket.save(ignore_permissions=not _agent)
        frappe.db.commit()

        # Insert system log / communication note
        actor_label = _("العميل") if not _agent else _("الوكيل")
        log_content = f"{actor_label} قام بإغلاق التذكرة/تعليمها كمحلولة."
        if rating:
            log_content += f" التقييم: {rating}/5."
        if feedback_extra:
            log_content += f" ملاحظات: {feedback_extra}"

        comm = frappe.get_doc({
            "doctype": "Communication",
            "communication_type": "Comment",
            "comment_type": "Info",
            "content": log_content,
            "sender": user,
            "reference_doctype": "HD Ticket",
            "reference_name": ticket_name,
            "sent_or_received": "Received" if not _agent else "Sent",
            "status": "Linked",
            "subject": _("إغلاق التذكرة والتقييم"),
        })
        comm.insert(ignore_permissions=True)
        frappe.db.commit()

        return mobile_response(200, data={
            "ticket_name": ticket_name,
            "status": ticket.status,
            "feedback_rating": ticket.feedback_rating,
        })

    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – close_ticket_with_feedback")
        return mobile_response(400, reason="Could not close ticket and save feedback")


# ─────────────────────────────────────────────────────────────────────────────
# INTERNAL HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _is_ticket_owned_by_customer(ticket: dict, user: str) -> bool:
    """Check if the given ticket belongs to the customer user."""
    if is_agent(user):
        return True
    cust_list = get_customer(user)
    return bool(
        ticket.get("raised_by") == user
        or ticket.get("owner") == user
        or ticket.get("contact") == user
        or (ticket.get("customer") and ticket.get("customer") in cust_list)
    )


def _get_ticket_assignments(ticket_name: str) -> list:
    """Return list of agents assigned to the ticket."""
    todo_rows = frappe.get_list(
        "ToDo",
        filters={
            "reference_type": "HD Ticket",
            "reference_name": ticket_name,
            "status": "Open",
        },
        pluck="allocated_to",
    )
    result = []
    for email in todo_rows:
        user_info = frappe.db.get_value(
            "User", email,
            ["name", "full_name", "first_name", "last_name", "user_image"],
            as_dict=True,
        )
        if user_info:
            result.append(user_info)
    return result


def _get_latest_communications(ticket_names: list) -> dict:
    """
    Fetch the latest communication for each ticket using frappe.get_list
    to ensure full permission checks on records and fields.
    """
    if not ticket_names:
        return {}
    latest = {}
    try:
        comms = frappe.get_list(
            "Communication",
            filters={
                "reference_doctype": "HD Ticket",
                "reference_name": ["in", ticket_names],
            },
            fields=["reference_name", "content", "sender", "creation"],
            order_by="creation desc",
            limit_page_length=len(ticket_names) * 10,
        )
        for c in comms:
            ref = c.reference_name
            if ref not in latest:
                latest[ref] = c
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Mobile API – _get_latest_communications")
    return latest


def _get_communications(
    ticket_name: str,
    is_customer_view: bool = False,
    ticket_raised_by: str = None,
    ticket_contact_email: str = None,
) -> list:
    """
    Return communications for a ticket.
    If is_customer_view is True, agent identities are masked with generic support name.
    """
    rows = frappe.get_list(
        "Communication",
        filters={
            "reference_doctype": "HD Ticket",
            "reference_name": ticket_name,
        },
        fields=[
            "name", "sender", "recipients", "subject",
            "content", "creation", "sent_or_received", "communication_medium",
        ],
        order_by="creation asc",
    )

    generic_name = None
    brand_logo = None
    if is_customer_view:
        generic_name = get_generic_agent_name()
        try:
            brand_logo = frappe.db.get_single_value("HD Settings", "brand_logo")
        except Exception:
            brand_logo = None

    for r in rows:
        r["attachments"] = frappe.get_list(
            "File",
            filters={
                "attached_to_doctype": "Communication",
                "attached_to_name": r["name"],
            },
            fields=["name", "file_name", "file_url"],
        )

        if is_customer_view:
            is_from_customer = (
                (ticket_raised_by and r["sender"] == ticket_raised_by)
                or (ticket_contact_email and r["sender"] == ticket_contact_email)
                or (frappe.session.user and r["sender"] == frappe.session.user)
                or (not is_agent(r["sender"]))
            )

            if is_from_customer:
                r["user"] = frappe.db.get_value(
                    "User", r["sender"],
                    ["full_name", "user_image"],
                    as_dict=True,
                ) or {}
            else:
                r["sender"] = generic_name
                r["user"] = {
                    "name": generic_name,
                    "full_name": generic_name,
                    "first_name": generic_name,
                    "last_name": "",
                    "email": "",
                    "user_image": brand_logo,
                }
        else:
            r["user"] = frappe.db.get_value(
                "User", r["sender"],
                ["full_name", "user_image"],
                as_dict=True,
            ) or {}

    return rows


def _get_comments(ticket_name: str) -> list:
    """Return internal agent comments for a ticket."""
    rows = frappe.get_list(
        "HD Ticket Comment",
        filters={"reference_ticket": ticket_name},
        fields=["name", "commented_by", "content", "creation", "is_pinned"],
        order_by="creation asc",
    )
    for r in rows:
        r["attachments"] = frappe.get_list(
            "File",
            filters={
                "attached_to_doctype": "HD Ticket Comment",
                "attached_to_name": r["name"],
            },
            fields=["name", "file_name", "file_url"],
        )
        r["user"] = frappe.db.get_value(
            "User", r["commented_by"],
            ["full_name", "user_image"],
            as_dict=True,
        ) or {}
    return rows


def _get_ticket_summary(user: str, agent_mode: bool) -> dict:
    """Calculate ticket KPI counters for top summary cards using frappe.get_list."""
    try:
        rows = frappe.get_list(
            "HD Ticket",
            fields=["status", "count(name) as cnt"],
            group_by="status",
        )
        counts = {r.status: r.cnt for r in rows}
        under_review     = counts.get(StatusEnum.underReview, 0)
        waiting_customer = counts.get(StatusEnum.awaitingCustomerInfo, 0)
        in_progress      = counts.get(StatusEnum.workInProgress, 0)
        return {
            "under_review":     under_review,
            "waiting_customer": waiting_customer,
            "in_progress":      in_progress,
            "open":             counts.get(StatusEnum.new, 0) + under_review + in_progress,
            "resolved":         counts.get(StatusEnum.resolved, 0),
            "closed":           counts.get(StatusEnum.closed, 0),
            "total":            sum(counts.values()),
            "by_status":        counts,
        }
    except Exception:
        return {}

