# Week 8 - RAG

Answers questions about real estate terminology, MLS fields
and market metrics using local reference documents.

## How it works

- Load approved knowledge documents.
- Split documents into overlapping chunks.
- Generate and cache local BGE embeddings.
- Retrieve the four most relevant chunks.
- Generate an answer using the local Qwen model.
- Return the answer and retrieved source references.

## Running the skill

Build or refresh the knowledge index:

    .venv/bin/python -B skills/rag/build_knowledge.py

Start the local worker from the project directory:

    .venv/bin/python -B skills/rag/rag_worker.py

Inside the sandbox, run:

    python3 /workspace/idx_rag_client.py "What does DOM mean?"

Stop the worker when it is no longer needed.

## Testing

    .venv/bin/python -B skills/rag/test_rag.py

All eight regression tests passed. Real-document generation,
unsupported questions and the Docker bridge were also tested.

See LOCAL_RAG.md for model details, knowledge sources,
test results and limitations.

The model files, knowledge documents and indexes must
be provisioned locally and are not included in Git.
