import re

AGENTS = (
    "propertySearchAgent",
    "marketStatsAgent",
    "recommendationAgent",
    "ragAgent",
    "emailDraftAgent",
    "semanticSearchAgent"
)


def detect_intents(message):
    if not isinstance(message, str) or not 1 <= len(message.strip()) <= 500:
        raise ValueError("Invalid message.")

    text = message.strip().lower()
    intents = []

    if text.startswith(("semantic search ", "semantic search:")):
        return ["semanticSearchAgent"]

    if re.search(r"\b(send|email|draft|compose|write)\b", text) and re.search(r"\b(email|mail|message)\b", text):
        return ["emailDraftAgent"]

    if re.search(r"\b(similar|recommend|recommendations|alternatives)\b", text):
        intents.append("recommendationAgent")

    definition = re.search(r"\b(what does|define|meaning of|explain|columns|schema|metadata)\b", text)
    statistical = re.search(r"\b(median|average|statistics|trends?|inventory|sold volume)\b", text)
    if (definition or (not statistical and re.search(r"\bwhat is\b", text))) and re.search(r"\b(dom|mls|rets|california_sold|rets_property|trestle|ratio|days on market|list-to-close)\b", text):
        intents.append("ragAgent")

    if "ragAgent" not in intents and re.search(r"\b(market|median|average|trends?|inventory|statistics|sold volume|days on market|list-to-close)\b", text):
        intents.append("marketStatsAgent")

    if "recommendationAgent" not in intents and "ragAgent" not in intents:
        if re.search(r"\b(homes?|houses?|condos?|properties|bedrooms?|bathrooms?)\b", text) or (
            "marketStatsAgent" not in intents
            and re.search(r"\b(find|search|show|looking for|property)\b", text)
        ):
            intents.append("propertySearchAgent")

    return [agent for agent in AGENTS if agent in intents]
