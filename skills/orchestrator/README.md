# Multi-Agent Orchestrator

This is the main entry point for the five real estate agents.

## Agents

- Property search: finds active MLS listings using search filters.
- Market statistics: provides local market data and trends.
- Recommendation: finds similar properties using internal listing IDs.
- RAG: answers questions using real estate reference documents.
- Email draft: creates drafts from previous search and market results.

## How it works

The router identifies the intent and calls the corresponding agent. Mixed property and market requests are separated and processed in parallel.

The session remembers the last returned properties so a user can ask for recommendations based on a previous result. Email drafts can include the property cards and market summary from the same session.

## Running the assistant

Inside the IDX sandbox:

    python3 -B /workspace/skills/orchestrator/main.py

The local workers must be running.

Example requests:

- Find single family homes in Irvine under $2 million and show market trends
- Similar to the first one
- What does DOM mean?
- Draft an email to my client

Enter reset to clear the session or exit to close it.

## Testing

From the project directory:

    .venv/bin/python -B skills/orchestrator/test_orchestrator.py

The live Docker integration test successfully returned property and market results in one request, passed the selected listing to the recommendation worker, contacted the RAG worker, generated an email draft and reset the session.

## Current limitations

The recommendation worker uses the completed local embedding index. Recommendation results, comparable-sale estimates and knowledge retrieval have been validated through the local database-backed bridge.

Intent routing is rule-based. Session memory is intended for a single-user local demonstration. Model-driven OpenClaw invocation has not yet been verified.

Email generation is draft-only. No email account or sending service is connected. External model calls are not needed for the local orchestration tests.
