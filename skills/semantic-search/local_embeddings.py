import os
from pathlib import Path
from functools import lru_cache

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / ".index" / "bge-small-en-v1.5"
CACHE = ROOT / ".index" / "model-cache"
MODEL = "BAAI/bge-small-en-v1.5"
DIMENSIONS = 384


@lru_cache(maxsize=1)
def load_model():
    if not MODEL_PATH.is_dir() or MODEL_PATH.is_symlink():
        raise RuntimeError("Local embedding model is unavailable.")

    os.environ["HF_HOME"] = str(CACHE)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    os.environ["DO_NOT_TRACK"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"

    import torch
    from sentence_transformers import SentenceTransformer

    device = "mps" if torch.backends.mps.is_available() else "cpu"

    return SentenceTransformer(
        str(MODEL_PATH),
        device=device,
        local_files_only=True,
        trust_remote_code=False,
        model_kwargs={"use_safetensors": True}
    )


def embed_batch(texts):
    if not isinstance(texts, list) or not 1 <= len(texts) <= 50:
        raise ValueError("Expected 1 to 50 texts.")

    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("Embedding texts must be nonempty.")

    import numpy as np

    vectors = load_model().encode(
        [text.strip()[:8000] for text in texts],
        batch_size=32,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False
    ).astype("float32")

    if vectors.shape != (len(texts), DIMENSIONS):
        raise ValueError("Unexpected embedding dimensions.")

    if not np.isfinite(vectors).all():
        raise ValueError("Invalid embedding values.")

    if not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5):
        raise ValueError("Embeddings must be normalized.")

    return vectors


def get_embedding(text):
    return embed_batch([text])[0].tolist()


def get_query_embedding(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Query must be nonempty.")

    return get_embedding(
        "Represent this sentence for searching relevant passages: " + text
    )
