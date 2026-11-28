import os

from openai import OpenAI

MODEL = "text-embedding-3-small"
DIMENSIONS = 1536


def get_embedding(text, api_key=None, *, authorized=False):
    if authorized is not True:
        raise RuntimeError("External embedding requests are disabled pending IDX authorization.")

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Embedding input must be nonempty text.")

    key = api_key if api_key is not None else os.environ.get("IDX_EMBEDDING_API_KEY")

    if not key or not key.strip():
        raise RuntimeError("An approved IDX embedding API key is required.")

    cleaned = text.replace("\n", " ").strip()[:8000]

    client = OpenAI(api_key=key, base_url="https://api.openai.com/v1", max_retries=0)
    response = client.embeddings.create(model=MODEL, input=cleaned)
    vector = response.data[0].embedding

    if len(vector) != DIMENSIONS:
        raise ValueError("Unexpected embedding dimensions.")

    return vector
