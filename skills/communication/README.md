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
- Internal listing IDs are removed.
- Responses are limited to 4000 characters.

## Testing

Tested message validation, conversation memory,
recommendations, mixed-agent requests and error handling.

The communication layer was also tested with the actual
local MLS database through Docker. Property searches,
market statistics and recommendations worked successfully.

## Pending

- Connect an authorized WhatsApp account.
- Add typing indicators and live message handling.
- Test authenticated user sessions.

The current version is a single-session local demo.
No WhatsApp messages or emails are sent.
