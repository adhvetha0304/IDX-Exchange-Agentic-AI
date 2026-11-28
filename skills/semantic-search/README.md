# Week 6: Embeddings and Vector Search

## Objective

Implement free-text semantic property search over active MLS listings using embedding cosine similarity and return the five highest-ranked results.

## Implementation

- Parameterized read-only retrieval from rets_property.
- Structured listing text incorporating L_Remarks and property attributes.
- OpenAI text-embedding-3-small integration with 1536-dimensional vectors.
- Local SQLite embedding storage with restricted permissions.
- Text-hash caching and stale-embedding detection.
- Cosine similarity ranking and top-five retrieval.
- Unique internal database identifiers for embedding storage.
- Original MLS identifiers retained in search results.
- Isolated Docker client and Mac-side worker.
- Explicit incomplete-index reporting.

## Verified results

- 39,067 active MLS records traversed successfully.
- Three duplicate MLS identifier groups identified and handled without storage collisions.
- Live database and persistent index coverage check completed in 8.37 seconds.
- Synthetic-vector ranking, caching and stale-index tests passed.
- Docker-to-Mac request-response integration passed.
- Docker networking disabled, root filesystem read-only, capabilities dropped.
- No external embedding API requests made.

## Offline tests

From the project root:

    .venv/bin/python skills/semantic-search/test_semantic.py

## Local worker

From the project root:

    .venv/bin/python skills/semantic-search/worker.py

The worker operates in API-disabled mode.

## Security

Database access remains read-only. Database credentials and the embedding index remain outside Docker and Git. No personal accounts or personal API credentials are required.

External embedding requests are disabled by default. No external requests may be enabled without approved IDX credentials, authorization to transmit listing data and an approved no-charge arrangement.

## Current limitations

The production embedding index is empty. The live runtime correctly reports index_incomplete rather than fabricating property results.

The required embedding model integration is implemented but genuine embedding generation and semantic relevance have not been tested. Full OpenClaw agent invocation has not been verified.

Duplicate MLS identifiers are handled at the storage level; duplicate-property deduplication is not implemented.

Full Week 6 functional acceptance remains pending authorized embedding generation and live top-five semantic search validation.

## Gemini embedding integration

The semantic search runtime uses gemini-embedding-001 with 1536-dimensional embeddings. The original OpenAI implementation is retained as an alternative.

Document embeddings use RETRIEVAL_DOCUMENT and search queries use RETRIEVAL_QUERY. Embeddings from different models are stored separately.

The indexing workflow supports bounded generation, persistent caching, stale embedding detection and resuming interrupted indexing.

Local request limits are 60 requests per rolling minute and 900 requests per rolling 24 hours. An estimated input budget of 24000 tokens per minute is also enforced. Provider-side limits remain authoritative.

## Commands

Check index coverage without external API requests:

    .venv/bin/python skills/semantic-search/manage_index.py status

Run the worker with external embedding requests disabled:

    .venv/bin/python skills/semantic-search/worker.py

Run regression tests:

    .venv/bin/python skills/semantic-search/test_semantic.py
    .venv/bin/python skills/semantic-search/test_gemini_workflow.py

The management CLI supports authorized indexing and semantic search. The worker also supports an explicitly authorized Gemini mode.

External processing requires IDX approval and an approved free-tier internship API key. API keys are entered through hidden terminal input and are not persisted by these commands.

## Validation results

- Gemini API connectivity verified.
- Eight successful embedding requests using fictional descriptions.
- Six fictional properties indexed and ranked using real embeddings.
- Correct semantic match ranked first.
- Top-five cosine similarity retrieval verified.
- Repeated indexing reused cached embeddings.
- Six permanent regression tests passed.
- Local MLS database connectivity verified.
- Isolated Docker-to-Mac bridge verified in API-disabled mode.

## Remaining limitations

The MLS database contains 39067 active records at the time of testing. Real MLS embeddings have not been generated.

Full MLS indexing and live agent acceptance testing remain pending approval for external data processing and a practical indexing strategy within the free-tier limits.

The local quota tracker does not account for requests made outside this application. The token budget is an estimate rather than an exact provider token count.

No personal accounts or paid API services are required by the tested workflow.
