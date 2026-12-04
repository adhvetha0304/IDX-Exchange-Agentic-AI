from email_service import EmailService
from email_scheduler import EmailScheduler
from email_transport import deliver_local
from formatting import remove_emojis


class EmailCommands:

    def __init__(self, assistant, call_agent, smtp_port=None):
        self.assistant = assistant
        self.service = EmailService(call_agent)
        self.scheduler = EmailScheduler(self.service)
        self.smtp_port = smtp_port

    def format_draft(self, draft):
        return remove_emojis(
            f"Email draft\n"
            f"Draft ID: {draft['draftId']}\n"
            f"Status: {draft['status']}\n"
            f"To: {draft['to']}\n"
            f"Subject: {draft['subject']}\n\n"
            f"{draft['body']}\n\n"
            + ("Email delivered to the local test receiver." if draft["sent"] else "No email has been sent.")
        )

    def handle(self, message):
        parts = message.split()

        if not parts or parts[0].lower() != "/email":
            return None

        if len(parts) >= 4 and parts[1] == "weekly":
            self.scheduler.register_report(
                parts[2], " ".join(parts[3:])
            )
            return "Weekly report registered for this session. No email has been sent."

        if len(parts) == 2 and parts[1] == "tick":
            result = self.scheduler.tick()
            return (
                f"Prepared {len(result['drafts'])} drafts. "
                f"Failures: {result['failures']}. "
                "No email has been sent."
            )

        if len(parts) == 2 and parts[1] == "pending":
            with self.service.queue.lock:
                pending = [
                    f"{draft['draftId']}: {draft['subject']}"
                    for draft in self.service.queue.drafts.values()
                    if draft["status"] == "pending_approval"
                ]
            return "\n".join(pending) or "No pending drafts."

        if len(parts) == 3 and parts[1] == "summary":
            draft = self.service.property_summary(
                parts[2], self.assistant.propertyCards
            )
            return self.format_draft(draft)

        if len(parts) >= 4 and parts[1] == "market":
            draft = self.service.market_report(
                parts[2], " ".join(parts[3:])
            )
            if draft is None:
                return "This week's report has already been prepared."
            return self.format_draft(draft)

        if len(parts) >= 4 and parts[1] == "recommend":
            listing_id = self.assistant.session.select_listing(
                " ".join(parts[3:])
            )

            if listing_id is None:
                return "Please select a property from the displayed results."

            draft = self.service.recommendation_digest(
                parts[2], listing_id
            )
            return self.format_draft(draft)

        if len(parts) >= 5 and parts[1] == "save":
            self.service.triggers.save_search(
                parts[2], parts[3], " ".join(parts[4:])
            )
            return "Search saved for this session. No email has been sent."

        if len(parts) == 3 and parts[1] == "check":
            draft = self.service.check_saved_search(parts[2])

            if draft is None:
                return "No additional matching properties found in the returned results."

            return self.format_draft(draft)

        if len(parts) == 3 and parts[1] == "preview":
            return self.format_draft(
                self.service.queue.preview(parts[2])
            )

        if len(parts) == 3 and parts[1] in ("approve", "reject"):
            draft = self.service.queue.review(
                parts[2], parts[1]
            )
            return (
                f"Draft status: {draft['status']}. "
                "No email has been sent."
            )

        if len(parts) == 3 and parts[1] == "delivery":
            if self.smtp_port is not None:
                try:
                    deliver_local(self.service.queue, parts[2], self.smtp_port)
                    return "Email delivered to the local test receiver."
                except (PermissionError, RuntimeError, ValueError, OSError):
                    return "Local delivery blocked or unsuccessful."
            try:
                result = self.service.queue.delivery_preview(parts[2])
            except (PermissionError, KeyError, ValueError):
                return "Delivery blocked. A valid draft must be approved before delivery. No email has been sent."
            return (
                f"Delivery status: {result['status']}. "
                "No email has been sent."
            )

        return (
            "Email commands:\n"
            "/email weekly RECIPIENT CITY\n"
            "/email tick\n"
            "/email pending\n"
            "/email summary RECIPIENT\n"
            "/email market RECIPIENT CITY\n"
            "/email recommend RECIPIENT first one\n"
            "/email save SEARCH_ID RECIPIENT QUERY\n"
            "/email check SEARCH_ID\n"
            "/email preview DRAFT_ID\n"
            "/email approve DRAFT_ID\n"
            "/email reject DRAFT_ID\n"
            "/email delivery DRAFT_ID"
        )
