import hashlib

from properties import get_target_listing, iter_candidates
from scoring import calculate_similarity_score, numeric
from comp_validation import validate_with_comps
from listing_text import build_listing_text
from vector_store import load_embedding
from gemini_embeddings import MODEL


def get_vector(store, row, model):
    text = build_listing_text(row)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return load_embedding(store, row["id"], model, digest)


def recommend_properties(connection, store, listing_id, model=MODEL):
    target = get_target_listing(connection, listing_id)

    if target is None:
        return {"status": "not_found", "results": []}

    target_vector = get_vector(store, target, model)

    if target_vector is None:
        return {
            "status": "index_incomplete",
            "message": "The target listing embedding is unavailable.",
            "results": []
        }

    ranked = {}
    missing = 0

    for candidate in iter_candidates(connection, target):
        vector = get_vector(store, candidate, model)

        if vector is None:
            missing += 1
            continue

        score = calculate_similarity_score(
            target, candidate, target_vector, vector
        )

        item = {
            "listing_id": str(candidate["id"]),
            "mls_listing_id": str(candidate.get("L_ListingID") or ""),
            "address": candidate.get("L_Address"),
            "city": candidate.get("L_City"),
            "property_type": candidate.get("L_Type_"),
            "price": numeric(candidate.get("L_SystemPrice")),
            "bedrooms": numeric(candidate.get("L_Keyword2")),
            "bathrooms": numeric(candidate.get("LM_Dec_3")),
            "sqft": numeric(candidate.get("LM_Int2_3")),
            **score
        }

        key = item["mls_listing_id"] or item["listing_id"]
        previous = ranked.get(key)

        if previous is None or (
            -item["totalScore"], item["listing_id"]
        ) < (
            -previous["totalScore"], previous["listing_id"]
        ):
            ranked[key] = item

    if missing:
        return {
            "status": "index_incomplete",
            "missingOrStale": missing,
            "results": []
        }

    results = sorted(
        ranked.values(),
        key=lambda item: (-item["totalScore"], item["listing_id"])
    )[:5]

    for item in results:
        if item["city"] and item["sqft"] and item["price"]:
            item["priceValidation"] = validate_with_comps(
                connection, item["city"], item["sqft"], item["price"]
            )
        else:
            item["priceValidation"] = {
                "status": "insufficient_listing_data",
                "comp_price": None,
                "delta_pct": None
            }

    return {"status": "ready", "results": results}
