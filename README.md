# IDX Exchange — Agentic AI Internship

**Fall 2026 | Agentic AI Development Project**

## Overview

This repository contains my work for the Agentic AI internship at IDX Exchange.

The project involves building an AI-powered real estate assistant using OpenClaw, Python, TypeScript, and MySQL. The main goal is to develop an agent that can understand natural language property queries, search MLS databases, and eventually support features such as market analysis, property recommendations, and conversational interactions.

The project is organized into weekly milestones covering the individual agents, their integration and the final capstone.

## Technology Stack

- **Python** — Data processing, backend development, and database connectivity
- **TypeScript** — Natural language query parsing and testing
- **MySQL** — Storage and querying of property listing data
- **OpenClaw** — AI agent development and orchestration
- **Node.js and npm** — JavaScript runtime and dependency management
- **Pandas and NumPy** — Data processing and numerical computing
- **Scikit-learn** — Machine learning utilities
- **SQLAlchemy and MySQL Connector** — Database connectivity

- **Sentence Transformers and FAISS** — Local embeddings and vector search
- **SQLite** — Embedding and knowledge caching
- **PyTorch and Transformers** — Local language model inference
- **Docker** — Isolated agent execution

## Development Progress

### Environment Setup

- [x] Installed and verified Node.js, npm, and OpenClaw
- [x] Configured a Python virtual environment and installed the required dependencies
- [x] Set up a local MySQL development environment
- [x] Imported and verified the provided MLS datasets
- [x] Tested Python-to-MySQL connectivity
- [x] Configured and registered a custom OpenClaw skill
- [ ] Complete AI model integration and end-to-end agent testing

### Week 1 — OpenClaw Architecture Fundamentals

During Week 1, I focused on understanding how OpenClaw works and how its different components can be used to build an AI agent.

I studied the role of skills, channels, sessions, tools, memory, and orchestration, and created an architecture document showing how a property-related query would move through the system, from the user to OpenClaw and eventually to the MLS databases.

**Deliverable:** [Week 1 — OpenClaw Architecture Documentation](docs/week1/Week1_OpenClaw_Architecture.pdf)

### Week 2 — Natural Language Property Search

During Week 2, I developed a property-search skill that takes a natural language query and converts it into structured filters that can later be used to search the MLS database.

The parser supports filters such as city, maximum price, number of bedrooms and bathrooms, property type, square footage, pool, view, and HOA fees.

I implemented the parser in TypeScript, created a Python version for use in the OpenClaw sandbox, and added a command-line interface and deployment script.

**Example query:**

`Show me 3-bedroom condos in Irvine under $1.5M with a pool.`

**Parsed output:**

```json
{
  "city": "Irvine",
  "maxPrice": 1500000,
  "beds": 3,
  "baths": null,
  "sqft": null,
  "type": "Condominium",
  "pool": "True",
  "hasView": null,
  "maxHOA": null
}
```

I tested the parser against 12 different property queries, and all 12 tests passed.

**Deliverable:** [Week 2 — Property Search Skill](skills/property-search/)

### Week 3 — MySQL Property Search Integration

Implemented parameterized property searches against the local MLS database, including pagination, formatted listing cards and sold comparables.

### Week 4 — Conversational Property Search

Added session memory, follow-up questions and incremental search filters so users can refine their property preferences across multiple messages.

### Week 5 — Market Statistics

Implemented median and average closing prices, days on market, price per square foot, list-to-close ratios, active inventory and monthly market trends.

[Market Statistics Skill](skills/market-stats/SKILL.md)

### Week 6 — Semantic Property Search

Implemented local semantic search using BGE embeddings, SQLite caching and FAISS.

The tested index covers 39,067 active listing records with 384-dimensional embeddings. Cached embeddings can be reused without repeated model inference.

[Semantic Search](skills/semantic-search/)

### Week 7 — Property Recommendations

Implemented property recommendations combining semantic similarity with structured property characteristics.

Historical sold properties are used to calculate indicative comparable-sale price estimates.

[Recommendation Agent](skills/recommendation/)

### Week 8 — Retrieval-Augmented Generation

Implemented document ingestion, overlapping text chunks, local embeddings and top-four context retrieval.

Indexed the official Real Estate Data Analyst Primer, Trestle metadata documentation and an Irvine market summary into 273 chunks. Local BGE retrieval and Qwen2.5-1.5B-Instruct-4bit answer generation have been tested, including the Docker bridge and insufficient-context handling.

[RAG Agent](skills/rag/)

### Week 9 — Multi-Agent Orchestration

Integrated property search, market statistics, semantic search, recommendations, knowledge retrieval and email drafting into a shared orchestration layer.

The system supports mixed requests and follow-up property selections. Local orchestration has been tested inside Docker. OpenClaw has connected to the local inference server, but model-driven agent routing still requires validation.

[Orchestrator](skills/orchestrator/)

### Week 10 — Communication Interface

Implemented a local communication handler with formatted property results, market summaries, recommendations and conversation memory.

The local interface has been tested against the MLS database. Live WhatsApp connectivity has been verified using synthetic agent responses through an authenticated OpenClaw bridge.

[Communication Module](skills/communication/)

### Week 11 — Email Workflows

Implemented property summary drafts, saved-search alerts, weekly market reports and recommendation digests.

Drafts require human approval. Local SMTP transmission has been tested. External email delivery remains disabled pending authorized SMTP configuration. Saved-search and weekly-report triggers have been tested locally. The bridge includes a five-minute scheduler with in-memory subscriptions. Database-backed weekly report generation and duplicate prevention have been verified through a manual scheduler tick.

### Week 12 — Capstone Integration

Completed local integration testing across the core MLS agents, including semantic search, recommendation handoffs and comparable-sale presentation.

Capstone documentation:

- [System Architecture](docs/capstone/ARCHITECTURE.md)
- [MLS Schema Annotations](docs/capstone/MLS_SCHEMA.md)
- [Project Reflection](docs/capstone/REFLECTION.md)

## Testing

The final regression run passed 51 Python tests and 39 individual TypeScript checks. Live local database queries, Docker communication, semantic retrieval, recommendations and local RAG generation were also tested.

## Data Sources

- rets_property: Active property listings.
- california_sold: Historical sold properties and market statistics.

## Data and Security

MLS datasets, database credentials, API keys and generated indexes are stored locally and excluded from Git.

The Docker sandbox has no network access and uses a read-only root filesystem with restricted privileges.

Database operations use parameterized read-only queries. Local embedding processing avoids external model API requests.

Email delivery requires explicit approval. Personal accounts are not part of the intended project workflow.

## Current Status

Core property search, market analytics, semantic search, recommendations, RAG and local communication workflows have been implemented and tested.

Local Qwen inference and basic function calling were tested successfully. Local model serving through MLX has been tested with OpenClaw. Live WhatsApp interception, property response formatting, market summaries, knowledge responses and session reset passed using synthetic agent data. Live MLS-backed WhatsApp retrieval and full model-driven agent execution remain unverified. Email drafting and approval work locally, with external delivery disabled.

Historical analytics depend on available MLS records. Comparable-sale estimates are indicative and are not formal appraisals.

## Local Demonstration

Run the local assistant with:

    .venv/bin/python -B scripts/demo.py

The demonstration requires the configured local MLS database,
local model files and dedicated Docker environment.
Enter exit to stop the assistant and its workers.

Local BGE embeddings are used as an alternative to the OpenAI
embedding model specified in the internship milestones.
Acceptance of this substitution has not been confirmed.

## WhatsApp Integration

The custom OpenClaw plugin forwards authorized direct messages to the local assistant through an authenticated loopback HTTP endpoint.

Live tests passed property response formatting, market summaries, knowledge responses with source attribution and session reset using synthetic data.

The bridge uses a sender allowlist, disabled groups, bounded requests and temporary authentication tokens. Actual MLS-backed WhatsApp retrieval, recommendations and external email delivery remain unverified.
