from database import fetch_active_listings
from embeddings import MODEL
from search import index_listing
from listing_text import build_listing_text
from vector_store import load_embedding
import hashlib


def iter_active_listings(connection, batch_size=500):
    after_id = 0

    while True:
        rows = fetch_active_listings(connection, after_id, batch_size)

        if not rows:
            return

        for row in rows:
            yield row

        next_id = rows[-1]["id"]

        if next_id <= after_id:
            raise RuntimeError("Invalid database pagination.")

        after_id = next_id


def inspect_coverage(database, store, model=MODEL):
    total = 0
    indexed = 0

    for row in iter_active_listings(database):
        total += 1
        text = build_listing_text(row)
        text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

        if load_embedding(store, row["id"], model, text_hash) is not None:
            indexed += 1

    return {
        "activeListings": total,
        "currentEmbeddings": indexed,
        "missingOrStale": total - indexed,
        "completeCoverage": total > 0 and indexed == total
    }


def build_index(database, store, embedder, model=MODEL):
    if not callable(embedder):
        raise ValueError("An explicitly supplied embedder is required.")

    processed = 0
    generated = 0
    cached = 0

    for row in iter_active_listings(database):
        processed += 1

        if index_listing(store, row, embedder, model):
            generated += 1
        else:
            cached += 1

    return {
        "processed": processed,
        "generated": generated,
        "cached": cached
    }
