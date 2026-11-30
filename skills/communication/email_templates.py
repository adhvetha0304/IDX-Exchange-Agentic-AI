import re

from formatting import clean_text, remove_emojis


SUBJECTS = {
    "property_summary": "Property Summary",
    "property_alert": "New Matching Properties",
    "market_report": "Weekly Real Estate Market Report",
    "recommendation_digest": "Recommended Properties"
}


def clean(value):
    return clean_text(remove_emojis(value)) if isinstance(value, str) else ""


def valid_recipient(recipient):
    return (
        isinstance(recipient, str)
        and len(recipient) <= 254
        and re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}",
            recipient
        ) is not None
    )


def build_email(kind, recipient, cards=None, market=None, comps=None):
    if kind not in SUBJECTS:
        raise ValueError("Invalid email type.")

    if not valid_recipient(recipient):
        raise ValueError("Invalid recipient email address.")

    properties = [clean(card) for card in (cards or [])[:5]]
    properties = [card for card in properties if card]

    comparables = [clean(card) for card in (comps or [])[:5]]
    comparables = [card for card in comparables if card]

    market = clean(market)

    if kind == "market_report":
        if not market:
            raise ValueError("Market information is required.")

        sections = [market]

    else:
        if not properties:
            raise ValueError("Property information is required.")

        introductions = {
            "property_summary": "Here are the property details:",
            "property_alert": "These properties match your saved search:",
            "recommendation_digest": "Here are some recommended properties:"
        }

        sections = [
            introductions[kind] + "\n\n" + "\n\n".join(properties)
        ]

        if kind == "property_summary" and comparables:
            sections.append(
                "Recent comparable sales:\n\n" + "\n\n".join(comparables)
            )

        if market:
            sections.append("Market overview:\n\n" + market)

    body = (
        "Hi,\n\n"
        + "\n\n".join(sections)
        + "\n\nPlease let me know if you have any questions."
        + "\n\nBest regards"
    )

    if len(body) > 12000:
        raise ValueError("Email draft is too long.")

    return {
        "status": "pending_approval",
        "type": kind,
        "to": recipient,
        "subject": SUBJECTS[kind],
        "body": body,
        "requiresApproval": True,
        "sent": False
    }
