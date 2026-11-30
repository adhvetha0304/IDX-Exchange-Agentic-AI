# Local semantic search

The semantic search uses BAAI/bge-small-en-v1.5 to generate
384-dimensional normalized embeddings locally.

All 39,067 active listings in the tested MLS snapshot were
embedded and stored in SQLite. FAISS is used for cosine
similarity search and returns the five closest listings.

The model runs offline in a restricted subprocess. No
external embedding API is required for local searches.

## Run a search

From the project root:

    .venv/bin/python -B skills/semantic-search/worker.py

Inside the isolated Docker sandbox:

    python3 /workspace/idx_semantic_client.py "Home with mountain views"

## Rebuild the FAISS index

Once all active listings have current local embeddings:

    .venv/bin/python -B skills/semantic-search/build_faiss.py

The builder checks listing coverage and rejects missing or
outdated embeddings before replacing the existing index.

## Storage and security

Model files, SQLite embeddings and the FAISS index stay
inside the ignored .index directory. Database queries are
read-only. Database credentials stay outside Docker.

## Testing

Three real semantic search queries returned five results
each. Semantic search and recommendations also passed
the local Docker integration tests.

The database currently has no reported indexes on
rets_property. Full coverage validation takes around
100 seconds per search. No database schema changes
were made to improve performance.

## Refresh embeddings

    .venv/bin/python -B skills/semantic-search/refresh_embeddings.py

Only missing or changed embeddings are generated.
The refresh test reused all 39,067 existing embeddings
without generating new ones.

Run build_faiss.py after refreshing to rebuild the FAISS
index from the current embeddings.

The reusable builder was tested against a temporary
index and reproduced every stored vector exactly.

Qualitative relevance review remains pending.
