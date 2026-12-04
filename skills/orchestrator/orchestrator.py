import re
from concurrent.futures import ThreadPoolExecutor
from router import AGENTS, detect_intents


class AgentRegistry:

    def __init__(self):
        self.agents = {}

    def register(self, name, handler):
        if name not in AGENTS:
            raise ValueError("Unknown agent.")

        if not callable(handler):
            raise ValueError("Invalid agent handler.")

        if name in self.agents:
            raise ValueError("Agent already registered.")

        self.agents[name] = handler

    def execute(self, name, message):
        if name not in self.agents:
            return {"status": "agent_unavailable"}

        try:
            result = self.agents[name](message)

            if not isinstance(result, dict):
                raise ValueError("Invalid agent response.")

            return result

        except Exception:
            return {
                "status": "error",
                "message": "The agent could not complete the request."
            }



def split_mixed_request(message):
    parts = re.split(
        r"\s+and\s+(?=(?:show|give|provide|tell|what|how)\b)",
        message.strip(),
        maxsplit=1,
        flags=re.IGNORECASE
    )

    if len(parts) != 2:
        return {}

    first, second = parts

    if detect_intents(second) == ["marketStatsAgent"]:
        property_query, market_query = first, second
    elif detect_intents(second) == ["propertySearchAgent"]:
        property_query, market_query = second, first
    else:
        return {}

    location = re.search(
        r"\bin\s+([A-Za-z][A-Za-z .'-]*?)(?=\s+(?:under|below|above|over|with|for|and|between|priced)\b|[,?!$0-9]|$)",
        property_query,
        re.IGNORECASE
    )

    if location and not re.search(r"\bin\s+[A-Za-z]", market_query, re.IGNORECASE):
        market_query += " in " + location.group(1).strip()

    return {
        "propertySearchAgent": property_query,
        "marketStatsAgent": market_query
    }


def orchestrate(message, registry, session=None):
    intents = detect_intents(message)
    arguments = {}

    if {"propertySearchAgent", "marketStatsAgent"}.issubset(intents):
        arguments.update(split_mixed_request(message))

    if session is not None:
        if message.strip().lower() == "reset":
            result = registry.execute("propertySearchAgent", "reset")

            if result.get("status") == "reset":
                session.reset()

            return {
                "status": result.get("status", "error"),
                "results": {"propertySearchAgent": result}
            }

        if not intents and (
            session.awaitingPropertyDetails
            or (
                session.lastIntent == "propertySearchAgent"
                and re.search(
                    r"\b(beds?|bedrooms?|baths?|bathrooms?|budget|price|under|below|above|pool|view|hoa|sqft|square feet|cheaper|expensive|condos?|townhouses?|townhomes?|homes?)\b",
                    message,
                    re.IGNORECASE
                )
            )
        ):
            intents = ["propertySearchAgent"]

        if "recommendationAgent" in intents:
            listing_id = session.select_listing(message)

            if listing_id is None:
                return {
                    "status": "followup",
                    "message": "Which property would you like similar recommendations for?",
                    "results": {}
                }

            arguments["recommendationAgent"] = listing_id

    if not intents:
        return {
            "status": "followup",
            "message": "How can I help with your real estate search?",
            "results": {}
        }

    with ThreadPoolExecutor(max_workers=min(len(intents), 5)) as executor:
        futures = {
            name: executor.submit(registry.execute, name, arguments.get(name, message))
            for name in intents
        }

        results = {
            name: future.result()
            for name, future in futures.items()
        }

    if session is not None and "propertySearchAgent" in results:
        session.remember_properties(results["propertySearchAgent"])

    completed = sum(
        result.get("status") == "ready"
        for result in results.values()
    )

    status = (
        "ready" if completed == len(results)
        else "partial" if completed
        else "pending"
    )

    return {
        "status": status,
        "intents": intents,
        "results": results
    }
