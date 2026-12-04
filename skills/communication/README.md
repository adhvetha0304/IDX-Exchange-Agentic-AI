# WhatsApp Communication

The communication layer connects incoming messages to
the multi-agent orchestrator from Week 9.

It supports property searches, market statistics,
recommendations, follow-up questions and email drafts.

## Usage

Run inside the IDX Docker sandbox:

    python3 -B /workspace/skills/communication/whatsapp_main.py

Example input:

    {"userId": "idx-demo-user", "message": "Find homes in Irvine"}

The local workers must be running for MLS queries.
Enter reset to clear the conversation or exit to stop
the program.

## Formatting

- Up to 5 matching or recommended properties.
- Clean text without decorative emojis.
- Property search results include listing IDs for property identification.
- Responses are limited to 4000 characters.

## Testing

Tested message validation, conversation memory,
recommendations, mixed-agent requests and error handling.

The communication layer was also tested with the actual
local MLS database through Docker. Property searches,
market statistics and recommendations worked successfully.

## OpenClaw integration

The restricted OpenClaw plugin connects WhatsApp messages
to the local orchestrator through an authenticated HTTP bridge.

Live WhatsApp routing has been verified with synthetic data.
The database-backed bridge has separately been verified with
property searches, market statistics, recommendations and
follow-up questions.

## Live local backend

Start the backend using:

    IDX_BRIDGE_TOKEN=<64-character-hex-token> .venv/bin/python -B scripts/demo.py --bridge

The bridge binds to localhost and requires authentication.

## Limitations

The current version supports a single authorized user.
End-to-end WhatsApp testing with actual MLS results was
completed on December 3, 2026.

Verified workflows include property search, conversational
refinement, recommendations, comparable-sale estimates,
market analytics, RAG retrieval, mixed-intent routing,
email draft generation and approval enforcement.

Observed response times ranged from approximately one second
for simple requests to 104 seconds for recommendations.

External email delivery is disabled.
