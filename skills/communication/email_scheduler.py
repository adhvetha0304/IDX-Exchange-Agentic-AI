import re
from datetime import datetime, timezone
from email_templates import valid_recipient


class EmailScheduler:

    def __init__(self, service):
        self.service = service
        self.reports = set()

    def register_report(self, recipient, city):
        if not valid_recipient(recipient):
            raise ValueError("Invalid recipient.")

        if not isinstance(city, str) or not re.fullmatch(
            r"[A-Za-z .'-]{1,100}", city.strip()
        ) or not re.search(r"[A-Za-z]", city):
            raise ValueError("Invalid city.")

        if len(self.reports) >= 100:
            raise RuntimeError("Report limit reached.")

        self.reports.add((recipient, city.strip()))

    def tick(self, now=None):
        now = now or datetime.now(timezone.utc)

        if now.tzinfo is None:
            raise ValueError("Timezone required.")

        drafts = []
        failures = 0

        for recipient, city in sorted(self.reports):
            try:
                draft = self.service.market_report(
                    recipient, city, now
                )

                if draft is not None:
                    drafts.append(draft)

            except Exception:
                failures += 1

        with self.service.triggers.lock:
            search_ids = list(self.service.triggers.searches)

        for search_id in search_ids:
            try:
                draft = self.service.check_saved_search(
                    search_id
                )

                if draft is not None:
                    drafts.append(draft)

            except Exception:
                failures += 1

        return {
            "drafts": drafts,
            "failures": failures,
            "sent": False
        }
