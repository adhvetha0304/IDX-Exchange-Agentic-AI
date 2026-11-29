import json
import subprocess

from orchestrator import AgentRegistry, orchestrate
from session import Session
from email_draft import draft_email

CLIENTS = {
    "propertySearchAgent": "/workspace/idx-conversation.py",
    "marketStatsAgent": "/workspace/idx_market_client.py",
    "recommendationAgent": "/workspace/idx_recommendation_client.py",
    "ragAgent": "/workspace/idx_rag_client.py"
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
        ["python3", "-B", CLIENTS[name], "--", str(value)],
        capture_output=True,
        text=True,
        check=True,
        timeout=330,
        env={"PATH": "/usr/local/bin:/usr/bin:/bin"}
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
                card for card in properties.get("listingCards", [])[:10]
                if isinstance(card, str)
            ]

        elif properties.get("status") == "followup":
            self.propertyCards = []

        if market.get("status") == "ready":
            summary = market.get("message")
            self.marketSummary = summary if isinstance(summary, str) else None

        if response.get("status") == "reset":
            self.propertyCards = []
            self.marketSummary = None

        return response
