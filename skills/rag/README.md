# Week 8 - RAG

This skill is for answering questions about real estate terminology, MLS fields and market statistics using reference documents.

## How it works

- Read documents from the knowledge folder.
- Split them into 600-character chunks with 100-character overlap.
- Store and reuse embeddings in SQLite.
- Retrieve the four most relevant chunks using cosine similarity.
- Pass the retrieved context to the answering function and include the sources.

## Running the skill

Start the worker from the project directory:

    .venv/bin/python -B skills/rag/rag_worker.py

Inside the sandbox, run:

    python3 /workspace/idx_rag_client.py "What does DOM mean?"

## Testing

    .venv/bin/python -B skills/rag/test_rag.py

The retrieval and answering pipeline was tested using synthetic documents and mock model responses. I also tested the connection between Docker and the local worker.

## Pending

The Real Estate Data Analyst Primer, Trestle metadata documentation and Week 5 market summaries still need to be added to the knowledge folder.

Actual embedding generation and live model responses are pending. External model calls are disabled by default.

The knowledge documents and SQLite index are excluded from Git. The skill currently supports text and Markdown files.
