import re

from email_templates import build_email
from email_queue import EmailQueue
from email_triggers import EmailTriggers
from formatting import format_recommendations


class EmailService:

    def __init__(self, call_agent):
        self.call_agent = call_agent
        self.queue = EmailQueue()
        self.triggers = EmailTriggers(self.queue)

    def fetch(self, agent, value):
        result = self.call_agent(agent, value)

        if not isinstance(result, dict) or result.get("status") != "ready":
            raise RuntimeError("Required information is unavailable.")

        return result

    def property_summary(self, recipient, properties, comparables=None):
        return self.queue.add(build_email(
            "property_summary",
            recipient,
            cards=properties,
            comps=comparables
        ))

    def recommendation_digest(self, recipient, listing_id):
        result = self.fetch("recommendationAgent", listing_id)

        if not result.get("results"):
            raise ValueError("No recommendations found.")

        return self.queue.add(build_email(
            "recommendation_digest",
            recipient,
            cards=[format_recommendations(result)]
        ))

    def market_report(self, recipient, city, now=None):
        if not isinstance(city, str) or not re.fullmatch(
            r"[A-Za-z .'-]{1,100}", city
        ):
            raise ValueError("Invalid city.")

        result = self.fetch(
            "marketStatsAgent",
            f"Show market statistics in {city}"
        )

        return self.triggers.weekly_report(
            recipient, city, result.get("message"), now
        )

    def check_saved_search(self, search_id):
        with self.triggers.lock:
            if search_id not in self.triggers.searches:
                raise ValueError("Saved search not found.")

            query = self.triggers.searches[search_id]["query"]

        result = self.fetch("propertySearchAgent", query)
        listings = []

        for card in result.get("listingCards", [])[:10]:
            if not isinstance(card, str):
                raise ValueError("Invalid property card.")

            match = re.search(
                r"^\s*Internal ID:\s*([0-9]+)\s*$",
                card,
                re.MULTILINE
            )

            if not match:
                raise ValueError("Missing property identifier.")

            listings.append({
                "listing_id": match.group(1),
                "card": card
            })

        return self.triggers.check_matches(search_id, listings)
