from unittest.mock import Mock, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api import ai


class TestHelpdeskAI(FrappeTestCase):
    @patch("helpdesk.api.ai._llm_services")
    @patch("helpdesk.api.ai._require_agent")
    def test_rephrase(self, _require_agent, get_services):
        get_services.return_value.rephrase_text.return_value = "A clearer reply"

        result = ai.rephrase("A rough reply", action="grammar")

        self.assertEqual(result, {"text": "A clearer reply"})
        call = get_services.return_value.rephrase_text.call_args
        self.assertEqual(call.args[0], "A rough reply")
        self.assertIn("Correct spelling, grammar", call.args[1])

    @patch("helpdesk.api.ai.is_agent", return_value=False)
    def test_ai_assistance_requires_agent(self, _is_agent):
        with self.assertRaises(frappe.PermissionError):
            ai.rephrase("Private ticket reply")

    @patch("helpdesk.api.ai.publish_event")
    @patch("helpdesk.api.ai.frappe.db.set_value")
    @patch("helpdesk.api.ai.frappe.db.get_single_value", return_value="")
    @patch("helpdesk.api.ai.frappe.db.exists", return_value=True)
    @patch("helpdesk.api.ai._llm_services")
    @patch("helpdesk.api.ai._valid_options", return_value=["Technical", "High", "Support"])
    @patch("helpdesk.api.ai._get_ticket")
    def test_analyze_and_apply_triage(
        self,
        get_ticket,
        _valid_options,
        get_services,
        _exists,
        _get_single_value,
        set_value,
        _publish_event,
    ):
        ticket = frappe._dict(
            name="101",
            subject="POS is offline",
            description="The terminal cannot connect",
            raised_by="customer@example.com",
            status="Open",
        )
        ticket.add_comment = Mock()
        get_ticket.return_value = ticket
        get_services.return_value.generate_structured.return_value = {
            "summary": "• POS is offline\n• Connection was checked\n• Inspect the local server",
            "sentiment": "Negative",
            "ticket_type": "Technical",
            "priority": "High",
            "agent_group": "Support",
        }

        result = ai.analyze_ticket("101", apply_triage=1)

        self.assertEqual(result["sentiment"], "Negative")
        values = set_value.call_args.args[2]
        self.assertEqual(values["ticket_type"], "Technical")
        self.assertEqual(values["priority"], "High")
        self.assertEqual(values["agent_group"], "Support")
        self.assertIn("POS is offline", values["ai_summary"])
        call = get_services.return_value.generate_structured.call_args
        self.assertEqual(call.kwargs["source_doctype"], "HD Ticket")
        self.assertIn("summary", call.kwargs["required_fields"])

    @patch("helpdesk.api.ai._llm_services")
    @patch("helpdesk.api.ai._article_candidates")
    @patch("helpdesk.api.ai._get_ticket")
    def test_article_search_falls_back_to_helpdesk_results(
        self, get_ticket, article_candidates, get_services
    ):
        get_ticket.return_value = frappe._dict(
            name="102", subject="Printer issue", description="Printer is offline"
        )
        article_candidates.return_value = [
            {
                "name": "printer-guide",
                "title": "Printer guide",
                "excerpt": "Check the connection",
                "url": "/support_link/kb/articles/printer-guide",
            }
        ]
        get_services.return_value.rank_items.side_effect = Exception("Provider unavailable")

        articles = ai.suggest_articles("102")

        self.assertEqual(len(articles), 1)
        self.assertEqual(articles[0]["name"], "printer-guide")

    @patch("helpdesk.api.ai._analyze_ticket")
    @patch("helpdesk.api.ai.frappe.set_user")
    def test_queued_analysis_enables_sentiment_escalation(self, set_user, analyze):
        ai.run_queued_analysis("103", apply_triage=False, user="customer@example.com")

        set_user.assert_called_once_with("customer@example.com")
        self.assertTrue(analyze.call_args.kwargs["escalate_sentiment"])
        self.assertFalse(analyze.call_args.kwargs["require_agent"])
