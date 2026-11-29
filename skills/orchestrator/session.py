import re


class Session:

    def __init__(self):
        self.lastResults = []
        self.lastIntent = None
        self.awaitingPropertyDetails = False

    def remember_properties(self, result):
        status = result.get("status")

        if status not in {"ready", "followup", "reset"}:
            return

        self.lastResults = []
        self.awaitingPropertyDetails = status == "followup"

        if status == "ready":
            for card in result.get("listingCards", [])[:10]:
                if not isinstance(card, str):
                    continue

                match = re.search(r"^Internal ID: ([0-9]+)$", card, re.MULTILINE)

                if match:
                    listing_id = int(match.group(1))

                    if 0 < listing_id <= 2**63 - 1:
                        self.lastResults.append(listing_id)

        self.lastIntent = "propertySearchAgent"

    def select_listing(self, message):
        if not self.lastResults:
            return None

        text = message.lower()

        explicit = re.search(r"\b(?:internal id|listing id)\s*[:#]?\s*(\d+)\b", text)

        if explicit:
            listing_id = int(explicit.group(1))
            return listing_id if listing_id in self.lastResults else None

        numbered = re.search(r"\b(?:property|listing|number|option)\s*#?\s*(\d+)\b", text)

        if numbered:
            position = int(numbered.group(1))
            return self.lastResults[position - 1] if 1 <= position <= len(self.lastResults) else None

        ordinals = (
            "first", "second", "third", "fourth", "fifth",
            "sixth", "seventh", "eighth", "ninth", "tenth"
        )

        for position, word in enumerate(ordinals):
            if re.search(r"\b" + word + r"\b", text):
                return self.lastResults[position] if position < len(self.lastResults) else None

        if re.search(r"\blast\b", text):
            return self.lastResults[-1]

        if len(self.lastResults) == 1:
            return self.lastResults[0]

        return None

    def reset(self):
        self.lastResults = []
        self.lastIntent = None
        self.awaitingPropertyDetails = False
