import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "semantic-search"))

from similarity import cosine_similarity


def numeric(value):
    if value is None or isinstance(value, bool):
        return None

    try:
        result = float(value)
        return result if math.isfinite(result) and result >= 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def difference(target, candidate, field):
    a = numeric(target.get(field))
    b = numeric(candidate.get(field))

    return abs(a - b) if a is not None and b is not None else None


def structured_similarity(target, candidate):
    score = 0

    price_diff = difference(target, candidate, "L_SystemPrice")

    if price_diff is not None:
        if price_diff < 50000:
            score += 20
        elif price_diff < 150000:
            score += 12
        elif price_diff < 300000:
            score += 5

    target_beds = numeric(target.get("L_Keyword2"))
    candidate_beds = numeric(candidate.get("L_Keyword2"))

    if target_beds is not None and target_beds == candidate_beds:
        score += 15

    target_city = str(target.get("L_City") or "").strip().casefold()
    candidate_city = str(candidate.get("L_City") or "").strip().casefold()

    if target_city and target_city == candidate_city:
        score += 15

    sqft_diff = difference(target, candidate, "LM_Int2_3")

    if sqft_diff is not None:
        if sqft_diff < 300:
            score += 10
        elif sqft_diff < 700:
            score += 5

    return score


def calculate_similarity_score(target, candidate, target_emb, candidate_emb):
    structured = structured_similarity(target, candidate)
    semantic = cosine_similarity(target_emb, candidate_emb)

    return {
        "structuredScore": structured,
        "semanticSimilarity": round(semantic, 6),
        "semanticScore": round(semantic * 40, 2),
        "totalScore": round(structured + semantic * 40, 2)
    }
