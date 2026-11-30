import hashlib

from embeddings import MODEL
from indexer import iter_active_listings
from listing_text import build_listing_text
from similarity import cosine_similarity
from vector_store import load_embedding, validate_vector


def search_properties(database, store, query, embedder, model=MODEL):
    if not isinstance(query, str) or not 5 <= len(query.strip()) <= 500:
        raise ValueError("Query must contain 5 to 500 characters.")

    if not callable(embedder):
        raise ValueError("An explicitly supplied embedder is required.")

    total = 0
    current = 0
    seen = set()

    for row in iter_active_listings(database):
        listing_id = str(row["id"])

        if row["id"] is None or listing_id in seen:
            raise RuntimeError("Missing or duplicate listing identifier.")

        seen.add(listing_id)
        total += 1

        text_hash = hashlib.sha256(
            build_listing_text(row).encode("utf-8")
        ).hexdigest()

        if load_embedding(store, listing_id, model, text_hash) is not None:
            current += 1

    coverage = {
        "activeListings": total,
        "currentEmbeddings": current,
        "missingOrStale": total - current
    }

    if total == 0:
        return {
            "status": "empty",
            "coverage": coverage,
            "results": []
        }

    if current != total:
        return {
            "status": "index_incomplete",
            "coverage": coverage,
            "results": []
        }

    query_vector = embedder(query.strip())
    validate_vector(query_vector, model)

    ranked = []

    for row in iter_active_listings(database):
        listing_id = str(row["id"])

        text_hash = hashlib.sha256(
            build_listing_text(row).encode("utf-8")
        ).hexdigest()

        vector = load_embedding(store, listing_id, model, text_hash)

        if vector is None:
            raise RuntimeError("Index changed during search.")

        ranked.append({
            "listing_id": listing_id,
            "mls_listing_id": row.get("L_ListingID"),
            "mls_number": row.get("L_DisplayId"),
            "address": row.get("L_Address"),
            "city": row.get("L_City"),
            "property_type": row.get("L_Type_"),
            "price": row.get("L_SystemPrice"),
            "bedrooms": row.get("L_Keyword2"),
            "bathrooms": float(row["LM_Dec_3"]) if row.get("LM_Dec_3") is not None else None,
            "square_feet": row.get("LM_Int2_3"),
            "score": cosine_similarity(query_vector, vector)
        })

        ranked.sort(key=lambda item: (-item["score"], item["listing_id"]))
        ranked = ranked[:5]

    return {
        "status": "ready",
        "model": model,
        "coverage": coverage,
        "results": ranked
    }
