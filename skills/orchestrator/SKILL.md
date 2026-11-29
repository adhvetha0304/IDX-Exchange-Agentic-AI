---
name: orchestrator
description: Route real estate requests to the property search, market statistics, recommendation, knowledge and email draft agents.
---

# Real Estate Assistant

The orchestrator supports property searches, market statistics, similar property recommendations, real estate knowledge questions and email drafts.

Start a local session using:

    python3 -B /workspace/skills/orchestrator/main.py

Provide one message per line and read the corresponding JSON response.

Keep the same process running for follow-up questions.

Use reset to clear the session and exit to end it.

Property and market requests can run in parallel. Recommendations can use previously returned property IDs.

Report unavailable results and incomplete indexes without inventing data.

Email requests produce drafts only. Never send emails or access personal accounts.

This is a single-user local demonstration. The required local workers must be running.
