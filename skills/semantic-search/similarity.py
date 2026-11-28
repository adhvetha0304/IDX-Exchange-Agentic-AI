import math


def cosine_similarity(a, b):
    if not a or not b or len(a) != len(b):
        raise ValueError("Vectors must be nonempty and have equal dimensions.")

    if any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in (*a, *b)):
        raise ValueError("Vectors must contain finite numeric values.")

    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))

    if norm_a == 0 or norm_b == 0:
        raise ValueError("Vectors must have nonzero magnitude.")

    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))


def rank_listings(query_vector, listings, top_k=5):
    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
        raise ValueError("top_k must be a positive integer.")

    ranked = []

    for listing in listings:
        score = cosine_similarity(query_vector, listing["embedding"])
        ranked.append({
            "listing_id": listing["listing_id"],
            "score": score
        })

    return sorted(ranked, key=lambda item: (-item["score"], str(item["listing_id"])))[:top_k]
