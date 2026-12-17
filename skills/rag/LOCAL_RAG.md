# Local RAG

The RAG agent uses BAAI/bge-small-en-v1.5 for embeddings
and Qwen2.5-1.5B-Instruct-4bit for local answer generation.

## Knowledge base

- Real Estate Data Analyst Primer (8 pages)
- Trestle Property Metadata (36 pages)
- Irvine market summary from Week 5

The knowledge base contains 45 documents and 273 chunks.
Documents are split into 600-character chunks with
100-character overlap. Embeddings are cached in SQLite.

Retrieval combines cosine similarity with exact MLS field
matching and returns the top four chunks.

## Generation

Requires mlx-lm and local model weights in
`.index/Qwen2.5-1.5B-Instruct-4bit`.

The local model runs through MLX LM with 4-bit quantization
on Apple silicon. Generation uses the retrieved context and
returns an answer with source references.

Unavailable information is reported as insufficient context.

## Testing

- All 8 RAG regression tests passed.
- Four real-document generation questions were validated.
- Unsupported questions and prompt injection were tested.
- Live Docker-to-RAG bridge tests passed.
- Bathroom count accuracy was verified after prompt refinement.

The two live bridge requests took 35.13 and 38.28 seconds.
A live WhatsApp request completed in approximately 22 seconds
after switching to the quantized model.
Response times vary depending on the question.

## Security

Embedding and answer generation run locally.
The generator runs in a restricted subprocess with network
access blocked. No external inference API is required.

Knowledge documents, model weights and indexes are excluded
from Git. Generated answers should still be checked against
their sources.
