def draft_email(message, property_cards=None, market_summary=None):
    if not isinstance(message, str) or not 5 <= len(message.strip()) <= 500:
        raise ValueError("Invalid email request.")

    cards = property_cards or []
    sections = []

    if cards:
        sections.append(
            "Here are the properties we discussed:\n\n"
            + "\n\n".join(cards[:5])
        )

    if market_summary:
        sections.append(
            "Here is a summary of the local housing market:\n\n"
            + market_summary
        )

    if not sections:
        return {
            "status": "followup",
            "message": "Which properties or market information should I include?",
            "sent": False
        }

    body = (
        "Hi,\n\n"
        + "\n\n".join(sections)
        + "\n\nPlease let me know if you would like more information "
        + "or want to explore any of these options.\n\nBest regards"
    )

    return {
        "status": "ready",
        "subject": "Real Estate Search and Market Update",
        "body": body,
        "requiresApproval": True,
        "sent": False
    }
