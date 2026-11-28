import hashlib

from embeddings import MODEL
from listing_text import build_listing_text
from similarity import rank_listings
from vector_store import save_embedding, load_embedding, load_embeddings, validate_vector


def index_listing(connection, row, embedder, model=MODEL):
    listing_id = str(row["id"])
    text = build_listing_text(row)
    text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

    cached = load_embedding(connection, listing_id, model, text_hash)

    if cached is not None:
        return False

    vector = embedder(text)
    save_embedding(connection, listing_id, model, text_hash, vector)
    return True


def semantic_search(connection, query, embedder, active_ids, model=MODEL):
    if not isinstance(query, str) or not 5 <= len(query.strip()) <= 500:
        raise ValueError("Query must contain 5 to 500 characters.")

    active_ids = {str(value) for value in active_ids}

    candidates = [
        item for item in load_embeddings(connection, model)
        if item["listing_id"] in active_ids
    ]

    if not candidates:
        raise RuntimeError("No active listing embeddings are available.")

    vector = embedder(query.strip())
    validate_vector(vector)

    return {
        "model": model,
        "indexedCandidates": len(candidates),
        "activeCandidates": len(active_ids),
        "completeCoverage": len(candidates) == len(active_ids),
        "results": rank_listings(vector, candidates, top_k=5)
    }
