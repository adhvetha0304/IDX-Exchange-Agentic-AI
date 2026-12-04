import json
import subprocess
from pathlib import Path

from orchestrator import AgentRegistry, orchestrate
from session import Session
from email_draft import draft_email

CLIENTS = {
    "savedSearchAgent": "/workspace/idx-property-search.py",
    "propertySearchAgent": "/workspace/idx-conversation.py",
    "marketStatsAgent": "/workspace/idx_market_client.py",
    "recommendationAgent": "/workspace/idx_recommendation_client.py",
    "ragAgent": "/workspace/idx_rag_client.py",
    "semanticSearchAgent": "/workspace/idx_semantic_client.py"
}


def call_agent(name, value):
    if name not in CLIENTS:
        raise ValueError("Unknown agent.")

    if name == "recommendationAgent":
        if type(value) is not int or not 0 < value <= 2**63 - 1:
            raise ValueError("Invalid listing ID.")
    elif not isinstance(value, str) or not 1 <= len(value.strip()) <= 500:
        raise ValueError("Invalid agent input.")

    result = subprocess.run(
        (
            ["docker", "--host", f"unix://{Path.home()}/.colima/idx-secure/docker.sock", "exec",
             "openclaw-sbx-workspace-18a1dc58f08c28157fa44e9a89e4b866",
             "python3", "-B", CLIENTS[name], "--", str(value)]
            if not Path("/workspace").is_dir()
            else ["python3", "-B", CLIENTS[name], "--", str(value)]
        ),
        capture_output=True,
        text=True,
        check=True,
        timeout=330,
        env={"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin", "DOCKER_CONFIG": str(Path.home() / ".openclaw-idx-internship/docker-config")}
    )

    payload = json.loads(result.stdout)

    if not isinstance(payload, dict):
        raise ValueError("Invalid agent response.")

    payload.pop("requestId", None)

    return payload


class Assistant:

    def __init__(self):
        self.session = Session()
        self.propertyCards = []
        self.marketSummary = None
        self.registry = AgentRegistry()

        for name in CLIENTS:
            if name == "savedSearchAgent":
                continue
            self.registry.register(
                name, lambda value, name=name: call_agent(name, value)
            )

        self.registry.register(
            "emailDraftAgent", self.create_email
        )

    def create_email(self, message):
        return draft_email(
            message, self.propertyCards, self.marketSummary
        )

    def handle(self, message):
        response = orchestrate(
            message, self.registry, self.session
        )

        results = response.get("results", {})
        properties = results.get("propertySearchAgent", {})
        market = results.get("marketStatsAgent", {})

        if properties.get("status") == "ready":
            self.propertyCards = [
                card for card in properties.get("listingCards", [])[:5]
                if isinstance(card, str)
            ]

        elif properties.get("status") == "followup":
            self.propertyCards = []

        for agent in ("semanticSearchAgent", "recommendationAgent"):
            if agent not in results:
                continue

            result = results[agent]
            self.propertyCards = []

            if result.get("status") == "ready":
                for listing in result.get("results", [])[:5]:
                    listing_id = str(listing.get("listing_id", ""))

                    if not listing_id.isdigit():
                        self.propertyCards = []
                        break

                    if not 0 < int(listing_id) <= 2**63 - 1:
                        self.propertyCards = []
                        break

                    card = [
                        f"Internal ID: {listing_id}",
                        f"Address: {listing.get('address', 'Unavailable')}",
                        f"City: {listing.get('city', 'Unavailable')}",
                        f"Price: {listing.get('price', 'Unavailable')}",
                        f"Bedrooms: {listing.get('bedrooms', 'Unavailable')}",
                        f"Bathrooms: {listing.get('bathrooms', 'Unavailable')}",
                        f"Sq ft: {listing.get('square_feet', listing.get('sqft', 'Unavailable'))}"
                    ]

                    self.propertyCards.append(chr(10).join(card))

            self.session.remember_properties({
                "status": "ready",
                "listingCards": self.propertyCards
            })

            self.session.lastIntent = agent

        if market.get("status") == "ready":
            summary = market.get("message")
            self.marketSummary = summary if isinstance(summary, str) else None

        if response.get("status") == "reset":
            self.propertyCards = []
            self.marketSummary = None

        return response
