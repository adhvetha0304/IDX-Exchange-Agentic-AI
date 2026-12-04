import os
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "orchestrator")
)

from assistant_runtime import Assistant
from handler import WhatsAppHandler
from bridge_server import create_server


def demo_agent(name, value):
    if name == "propertySearchAgent":
        if value.strip().lower() == "reset":
            return {
                "status": "reset",
                "message": "Your search preferences have been cleared."
            }

        return {
            "status": "ready",
            "listingCards": [
                "Synthetic listing - Internal ID: 1001\n"
                "City: Irvine\n"
                "Price: $1,250,000\n"
                "Bedrooms: 3\nBathrooms: 2\nSq ft: 1850",
                "Synthetic listing - Internal ID: 1002\n"
                "City: Irvine\n"
                "Price: $1,450,000\n"
                "Bedrooms: 4\nBathrooms: 3\nSq ft: 2200"
            ]
        }

    if name == "marketStatsAgent":
        return {
            "status": "ready",
            "message": (
                "Synthetic Irvine market example\n"
                "Median sale price: $1,300,000\n"
                "Active inventory: 120\n"
                "Average days on market: 32"
            )
        }

    if name == "ragAgent":
        return {
            "status": "ready",
            "answer": "DOM stands for Days on Market.",
            "sources": ["Synthetic demonstration fixture"]
        }

    return {
        "status": "unavailable",
        "message": "This feature is unavailable in synthetic demo mode."
    }


def main():
    token = os.environ["IDX_BRIDGE_TOKEN"]

    with patch("assistant_runtime.call_agent", side_effect=demo_agent):
        handler = WhatsAppHandler(Assistant())

        with create_server(handler, token) as server:
            print("IDX synthetic demonstration backend ready", flush=True)

            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
