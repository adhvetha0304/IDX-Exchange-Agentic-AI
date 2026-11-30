import hashlib
import numpy as np
import faiss

from pathlib import Path
from indexer import iter_active_listings
from listing_text import build_listing_text
from vector_store import load_embedding, validate_vector
from local_embeddings import MODEL, DIMENSIONS

INDEX_PATH = Path(__file__).resolve().parent / ".index/listings-bge-small.faiss"


def search_faiss(database, store, question, embedder):
    if not isinstance(question, str) or not 5 <= len(question.strip()) <= 500:
        raise ValueError("Query must contain 5 to 500 characters.")

    if INDEX_PATH.is_symlink() or INDEX_PATH.parent.is_symlink():
        raise RuntimeError("Invalid FAISS index path.")

    if not INDEX_PATH.is_file():
        return {"status": "index_incomplete", "results": []}

    if INDEX_PATH.stat().st_mode & 0o077:
        raise RuntimeError("Invalid FAISS index permissions.")

    index = faiss.read_index(str(INDEX_PATH))

    if index.d != DIMENSIONS or index.metric_type != faiss.METRIC_INNER_PRODUCT:
        raise RuntimeError("Incompatible FAISS index.")

    indexed_ids = faiss.vector_to_array(index.id_map).tolist()
    index_ids = set(indexed_ids)
    active_ids = set()
    current = 0

    for row in iter_active_listings(database, batch_size=50):
        listing_id = int(row["id"])

        if listing_id in active_ids:
            raise RuntimeError("Duplicate internal listing identifier.")

        active_ids.add(listing_id)

        digest = hashlib.sha256(
            build_listing_text(row).encode()
        ).hexdigest()

        vector = load_embedding(store, listing_id, MODEL, digest)

        if vector is None:
            continue

        if listing_id not in index_ids:
            continue

        if np.array_equal(
            index.reconstruct(listing_id),
            np.asarray(vector, dtype="float32")
        ):
            current += 1

    coverage = {
        "activeListings": len(active_ids),
        "currentEmbeddings": current,
        "missingOrStale": len(active_ids) - current
    }

    if not active_ids:
        return {"status": "empty", "coverage": coverage, "results": []}

    if current != len(active_ids) or index_ids != active_ids or index.ntotal != len(active_ids):
        return {
            "status": "index_incomplete",
            "coverage": coverage,
            "results": []
        }

    vector = embedder(question.strip())
    validate_vector(vector, MODEL)

    query = np.asarray([vector], dtype="float32")
    faiss.normalize_L2(query)

    scores, matches = index.search(query, min(5, index.ntotal))

    ranked = {
        int(listing_id): float(score)
        for listing_id, score in zip(matches[0], scores[0])
    }

    results = []

    from database import fetch_active_listings

    for listing_id in ranked:
        rows = fetch_active_listings(database, listing_id - 1, 1)

        if len(rows) != 1 or int(rows[0]["id"]) != listing_id:
            raise RuntimeError("Ranked listing is unavailable.")

        row = rows[0]

        results.append({
            "listing_id": str(listing_id),
            "mls_listing_id": row.get("L_ListingID"),
            "mls_number": row.get("L_DisplayId"),
            "address": row.get("L_Address"),
            "city": row.get("L_City"),
            "property_type": row.get("L_Type_"),
            "price": row.get("L_SystemPrice"),
            "bedrooms": row.get("L_Keyword2"),
            "bathrooms": float(row["LM_Dec_3"]) if row.get("LM_Dec_3") is not None else None,
            "square_feet": row.get("LM_Int2_3"),
            "score": ranked[listing_id]
        })

    results.sort(key=lambda item: (-item["score"], item["listing_id"]))

    return {
        "status": "ready",
        "model": MODEL,
        "coverage": coverage,
        "results": results
    }
