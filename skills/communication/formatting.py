import re



def remove_emojis(value):
    pattern = re.compile(
        "["
        "\U0001F000-\U0001FAFF"
        "\u2600-\u27BF"
        "\uFE0F"
        "\u200D"
        "\u20E3"
        "]"
    )

    return "\n".join(
        pattern.sub("", line).strip()
        for line in value.splitlines()
    ).strip()


def clean_text(value):
    if not isinstance(value, str):
        return ""

    return "\n".join(
        line for line in value.splitlines()
        if not re.match(
            r"^\s*Internal ID\s*:", line, re.IGNORECASE
        )
    ).strip()


def format_properties(result):
    cards = result.get("listingCards", [])[:5]

    if not cards:
        return "No matching properties found."

    lines = ["*Matching properties*"]

    for number, card in enumerate(cards, 1):
        lines.append(f"{number}. {clean_text(card)}")

    return "\n\n".join(lines)


def format_recommendations(result):
    listings = result.get("results", [])[:5]

    if not listings:
        return "No similar properties found."

    lines = ["*Similar properties*"]

    for number, listing in enumerate(listings, 1):
        address = listing.get("address") or "Address unavailable"
        city = listing.get("city") or ""
        price = listing.get("price")
        beds = listing.get("bedrooms")
        baths = listing.get("bathrooms")
        sqft = listing.get("square_feet")

        price_text = (
            f"${price:,.0f}"
            if isinstance(price, (int, float))
            else "Price unavailable"
        )

        lines.append(
            f"{number}. {address}, {city}\n"
            f"Price: {price_text}\n"
            f"Beds: {beds if beds is not None else 'N/A'} | "
            f"Baths: {baths if baths is not None else 'N/A'}\n"
            f"Sq ft: {sqft if sqft is not None else 'N/A'}"
        )

    return "\n\n".join(lines)


def format_agent(name, result):
    status = result.get("status")

    if status == "error":
        return "Sorry, I couldn't complete that request."

    if status == "model_disabled":
        return "Knowledge answer generation is not available yet."

    if status == "knowledge_missing":
        return "The required knowledge documents are not available yet."

    if status == "index_incomplete":
        return "The search index needs to be updated."

    if status == "reset":
        return "Your search preferences have been cleared."

    if status != "ready":
        return clean_text(result.get("message")) or "This request is not available yet."

    if name == "propertySearchAgent":
        return format_properties(result)

    if name == "marketStatsAgent":
        return "*Market summary*\n\n" + clean_text(result.get("message"))

    if name == "recommendationAgent":
        return format_recommendations(result)

    if name == "ragAgent":
        answer = clean_text(result.get("answer"))
        sources = result.get("sources", [])

        if sources:
            answer += "\n\nSources: " + ", ".join(
                clean_text(s) for s in sources if isinstance(s, str)
            )

        return answer

    if name == "emailDraftAgent":
        return (
            "*Email draft — not sent*\n\n"
            + clean_text(result.get("subject"))
            + "\n\n"
            + clean_text(result.get("body"))
            + "\n\nApproval is required before sending."
        )

    return "This request is not supported."


def format_for_whatsapp(response):
    sections = []

    for name, result in response.get("results", {}).items():
        sections.append(format_agent(name, result))

    if not sections:
        sections.append(
            clean_text(response.get("message"))
            or "Sorry, I couldn't complete that request."
        )

    message = "\n\n".join(section for section in sections if section)

    if len(message) > 4000:
        message = message[:3960].rstrip() + "\n\n[Response shortened]"

    return remove_emojis(message)
