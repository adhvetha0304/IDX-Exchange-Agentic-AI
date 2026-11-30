from datetime import datetime, timezone
from threading import Lock

from email_templates import build_email, valid_recipient


class EmailTriggers:

    def __init__(self, queue):
        self.queue = queue
        self.searches = {}
        self.reports = {}
        self.lock = Lock()

    def save_search(self, search_id, recipient, query):
        if not isinstance(search_id, str) or not 1 <= len(search_id) <= 64:
            raise ValueError("Invalid search identifier.")

        if not valid_recipient(recipient):
            raise ValueError("Invalid recipient.")

        if not isinstance(query, str) or not 5 <= len(query.strip()) <= 500:
            raise ValueError("Invalid search query.")

        with self.lock:
            if search_id in self.searches:
                raise ValueError("Search already exists.")

            if len(self.searches) >= 100:
                raise RuntimeError("Saved search limit reached.")

            self.searches[search_id] = {
                "recipient": recipient,
                "query": query.strip(),
                "seen": set()
            }

    def check_matches(self, search_id, listings):
        if not isinstance(listings, list) or len(listings) > 50:
            raise ValueError("Invalid listing batch.")

        with self.lock:
            if search_id not in self.searches:
                raise ValueError("Saved search not found.")

            search = self.searches[search_id]
            fresh = {}

            for listing in listings:
                listing_id = listing.get("listing_id")
                card = listing.get("card")

                if not isinstance(listing_id, str) or not listing_id:
                    raise ValueError("Invalid listing identifier.")

                if not isinstance(card, str) or not card.strip():
                    raise ValueError("Invalid property card.")

                if listing_id not in search["seen"]:
                    fresh.setdefault(listing_id, card)

            if not fresh:
                return None

            selected = list(fresh.items())[:5]

            draft = build_email(
                "property_alert",
                search["recipient"],
                cards=[card for _, card in selected]
            )

            pending = self.queue.add(draft)

            search["seen"].update(
                listing_id for listing_id, _ in selected
            )

            return pending

    def weekly_report(self, recipient, city, market, now=None):
        if not valid_recipient(recipient):
            raise ValueError("Invalid recipient.")

        if not isinstance(city, str) or not 1 <= len(city.strip()) <= 100:
            raise ValueError("Invalid city.")

        now = now or datetime.now(timezone.utc)

        if now.tzinfo is None:
            raise ValueError("Timezone is required.")

        year, week, _ = now.astimezone(timezone.utc).isocalendar()

        key = (recipient, city.strip().casefold())

        with self.lock:
            previous = self.reports.get(key)

            if previous is not None and previous >= (year, week):
                return None

            draft = build_email(
                "market_report",
                recipient,
                market=market
            )

            pending = self.queue.add(draft)
            self.reports[key] = (year, week)

            return pending
