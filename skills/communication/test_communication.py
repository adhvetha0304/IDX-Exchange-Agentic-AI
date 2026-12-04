import unittest
from unittest.mock import Mock, patch
from datetime import datetime, timezone, timedelta

from formatting import format_for_whatsapp, remove_emojis
from handler import WhatsAppHandler
from email_templates import build_email, valid_recipient
from email_queue import EmailQueue
from email_service import EmailService


class CommunicationTests(unittest.TestCase):

    def setUp(self):
        self.cards = [
            f"Test property {i}\nPrice: $750,000\nInternal ID: {i}"
            for i in range(1, 8)
        ]
        self.recipient = "client@example.invalid"

    def test_property_formatting(self):
        result = format_for_whatsapp({
            "results": {
                "propertySearchAgent": {
                    "status": "ready",
                    "listingCards": self.cards
                }
            }
        })
        self.assertIn("Test property 5", result)
        self.assertNotIn("Test property 6", result)
        self.assertNotIn("Internal ID", result)
        self.assertEqual(remove_emojis(result), result)
        self.assertLessEqual(len(result), 4000)

    def test_unknown_user(self):
        assistant = Mock()
        handler = WhatsAppHandler(assistant)
        result = handler.handle("Find homes", "unknown-user")
        self.assertEqual(result, "This session is not available.")
        assistant.handle.assert_not_called()

    def test_invalid_message(self):
        assistant = Mock()
        handler = WhatsAppHandler(assistant)
        handler.handle("", "idx-demo-user")
        handler.handle("a" * 501, "idx-demo-user")
        assistant.handle.assert_not_called()

    def test_unavailable_rag(self):
        result = format_for_whatsapp({
            "results": {
                "ragAgent": {"status": "model_disabled"}
            }
        })
        self.assertIn("not available yet", result)

    def test_email_templates(self):
        for kind in [
            "property_summary",
            "property_alert",
            "market_report",
            "recommendation_digest"
        ]:
            draft = build_email(
                kind,
                self.recipient,
                cards=self.cards,
                market="Test market summary"
            )
            self.assertEqual(draft["status"], "pending_approval")
            self.assertFalse(draft["sent"])
            self.assertTrue(draft["requiresApproval"])
            self.assertNotIn("Internal ID", draft["body"])

    def test_invalid_recipient(self):
        for address in [
            "",
            "invalid",
            "client@example.invalid\nBcc: other@example.invalid"
        ]:
            self.assertFalse(valid_recipient(address))

    def test_approval_required(self):
        queue = EmailQueue()
        draft = queue.add(build_email(
            "property_summary",
            self.recipient,
            cards=self.cards
        ))
        with self.assertRaises(PermissionError):
            queue.delivery_preview(draft["draftId"])

    def test_delivery_block_message(self):
        handler = WhatsAppHandler(Mock(), Mock())
        draft = handler.email.service.queue.add(build_email(
            "property_summary", self.recipient, cards=self.cards
        ))
        result = handler.handle(
            "/email delivery " + draft["draftId"], "idx-demo-user"
        )
        self.assertIn("Delivery blocked", result)
        self.assertIn("must be approved", result)
        self.assertEqual(handler.email.service.queue.preview(
            draft["draftId"]
        )["status"], "pending_approval")

    def test_approved_delivery_disabled(self):
        queue = EmailQueue()
        draft = queue.add(build_email(
            "property_summary",
            self.recipient,
            cards=self.cards
        ))
        queue.review(draft["draftId"], "approve")
        result = queue.delivery_preview(draft["draftId"])
        self.assertEqual(result["status"], "delivery_disabled")
        self.assertFalse(result["sent"])

    def test_rejected_delivery(self):
        queue = EmailQueue()
        draft = queue.add(build_email(
            "property_summary",
            self.recipient,
            cards=self.cards
        ))
        queue.review(draft["draftId"], "reject")
        with self.assertRaises(PermissionError):
            queue.delivery_preview(draft["draftId"])
        with self.assertRaises(ValueError):
            queue.review(draft["draftId"], "approve")

    def test_saved_search_duplicates(self):
        agent = Mock(return_value={
            "status": "ready",
            "listingCards": self.cards[:2]
        })
        service = EmailService(agent)
        service.triggers.save_search(
            "demo",
            self.recipient,
            "Find homes in Irvine under $1 million"
        )
        draft = service.check_saved_search("demo")
        self.assertEqual(draft["status"], "pending_approval")
        self.assertIsNone(service.check_saved_search("demo"))

    def test_weekly_report_duplicates(self):
        service = EmailService(Mock(return_value={
            "status": "ready",
            "message": "Test median price: $750,000"
        }))
        now = datetime(2026, 11, 30, tzinfo=timezone.utc)
        first = service.market_report(
            self.recipient, "Irvine", now
        )
        self.assertFalse(first["sent"])
        self.assertIsNone(service.market_report(
            self.recipient, "Irvine", now + timedelta(days=1)
        ))
        self.assertIsNotNone(service.market_report(
            self.recipient, "Irvine", now + timedelta(days=7)
        ))

    def test_agent_failure(self):
        service = EmailService(Mock(return_value={
            "status": "error"
        }))
        with self.assertRaises(RuntimeError):
            service.market_report(self.recipient, "Irvine")
        self.assertEqual(len(service.queue.drafts), 0)


    def test_local_delivery_commands(self):
        handler = WhatsAppHandler(Mock(), Mock(), smtp_port=2525)
        queue = handler.email.service.queue
        draft = queue.add(build_email(
            "property_summary", "client@example.test", cards=self.cards
        ))
        draft_id = draft["draftId"]
        user = "idx-demo-user"

        with patch("email_transport.smtplib.SMTP") as smtp:
            smtp.return_value.__enter__.return_value.send_message.return_value = {}
            command = "/email delivery " + draft_id

            self.assertIn("blocked", handler.handle(command, user))
            smtp.assert_not_called()

            self.assertIn("approved", handler.handle("/email approve " + draft_id, user))
            self.assertIn("delivered", handler.handle(command, user))
            self.assertTrue(queue.preview(draft_id)["sent"])
            self.assertIn("delivered", handler.handle("/email preview " + draft_id, user))

            self.assertIn("blocked", handler.handle(command, user))
            self.assertEqual(smtp.call_count, 1)

    def test_local_delivery_recipient_restriction(self):
        handler = WhatsAppHandler(Mock(), Mock(), smtp_port=2525)
        queue = handler.email.service.queue
        draft = queue.add(build_email(
            "property_summary", "client@example.invalid", cards=self.cards
        ))
        draft_id = draft["draftId"]
        queue.review(draft_id, "approve")

        with patch("email_transport.smtplib.SMTP") as smtp:
            result = handler.handle(
                "/email delivery " + draft_id, "idx-demo-user"
            )
            self.assertIn("blocked", result)
            smtp.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
