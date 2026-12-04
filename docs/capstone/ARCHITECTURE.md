# System Architecture

## Architecture diagram

~~~mermaid
flowchart TD
    U[User] --> W[WhatsApp - synthetic integration verified]
    W --> O[OpenClaw - authenticated bridge]
    O --> H[Communication handler]
    T[Local test interface] --> H
    H --> R[Orchestrator]
    R <--> S[Session memory]
    R --> P[Property search]
    R --> M[Market statistics]
    R --> E[Semantic search]
    R --> A[Recommendations]
    R --> K[RAG]
    R --> D[Email drafting]
    P --> PW[Property worker]
    M --> MW[Market worker]
    E --> SW[Semantic worker]
    A --> RW[Recommendation worker]
    K --> KW[Knowledge worker]
    PW --> DB1[(rets_property)]
    PW --> DB2[(california_sold)]
    MW --> DB1
    MW --> DB2
    SW --> DB1
    SW --> F[(FAISS index)]
    RW --> DB1
    RW --> DB2
    RW --> V[(SQLite embeddings)]
    KW --> KD[(Knowledge index)]
    KD --> G[Local Qwen answer generation]
    D --> Q[Human approval queue]
    Q --> SMTP[Local SMTP test receiver]
~~~

## Implementation

- TypeScript handles structured property search and market analytics.
- Python handles embeddings, recommendations, RAG and orchestration.
- Local FAISS indexes cover 39,067 active listing records.
- BGE embeddings have 384 dimensions.
- The RAG knowledge index contains 273 chunks from 45 documents.
- Local Qwen generation uses retrieved context and returns source references.
- Recommendations combine semantic and structured similarity.
- Historical sales provide indicative price assessments.
- Conversation memory supports follow-up property selections.
- Validated request-response files connect Docker to local workers.

## Security

- Dedicated internship OpenClaw profile.
- Network-disabled Docker sandbox with read-only root filesystem.
- Restricted container privileges and capabilities.
- Database credentials remain outside Docker.
- Parameterized, read-only MLS queries.
- Human approval required for email delivery.
- Credentials, MLS exports and indexes excluded from Git.
- No personal account connections in the intended workflow.

## Limitations

The current implementation supports a single demonstration session.
Official reference documents have been indexed and local RAG generation has been tested. Generated answers should still be checked against their sources.
Local inference through MLX has been connected to OpenClaw. Live WhatsApp integration has been verified using synthetic agent responses. Live MLS-backed retrieval and full model-driven routing remain unverified. Local SMTP transmission has been tested; external delivery is disabled.
Comparable-sale estimates are not formal appraisals.
Historical analytics depend on available MLS records.

## WhatsApp Communication Path

WhatsApp -> Restricted OpenClaw Gateway -> IDX Plugin -> Authenticated HTTP Bridge -> WhatsApp Handler -> Orchestrator -> Agent Interface -> Response Formatter -> WhatsApp.

The live integration uses synthetic agent responses. Database-backed agents were tested separately through the local runtime.
