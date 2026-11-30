import sqlite3
import json
import math


def initialize_store(connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS listing_embeddings (
            listing_id TEXT NOT NULL,
            model TEXT NOT NULL,
            text_hash TEXT NOT NULL,
            embedding TEXT NOT NULL,
            PRIMARY KEY (listing_id, model)
        )
    """)
    connection.commit()


def validate_vector(vector, model=None):
    dimensions = 384 if model == "BAAI/bge-small-en-v1.5" else 1536

    if not isinstance(vector, list) or len(vector) != dimensions:
        raise ValueError("Invalid embedding dimensions.")

    if any(type(x) not in (int, float) or not math.isfinite(x) for x in vector):
        raise ValueError("Invalid embedding values.")

    if not any(vector):
        raise ValueError("Embedding cannot be a zero vector.")


def save_embedding(connection, listing_id, model, text_hash, vector):
    validate_vector(vector, model)

    connection.execute("""
        INSERT INTO listing_embeddings
        (listing_id, model, text_hash, embedding)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(listing_id, model) DO UPDATE SET
            text_hash = excluded.text_hash,
            embedding = excluded.embedding
    """, (str(listing_id), model, text_hash, json.dumps(vector)))

    connection.commit()


def load_embedding(connection, listing_id, model, text_hash):
    row = connection.execute("""
        SELECT embedding FROM listing_embeddings
        WHERE listing_id = ? AND model = ? AND text_hash = ?
    """, (str(listing_id), model, text_hash)).fetchone()

    if row is None:
        return None

    vector = json.loads(row[0])
    validate_vector(vector, model)
    return vector


def load_embeddings(connection, model):
    cursor = connection.execute("""
        SELECT listing_id, embedding
        FROM listing_embeddings WHERE model = ?
    """, (model,))

    for listing_id, embedding in cursor:
        vector = json.loads(embedding)
        validate_vector(vector, model)
        yield {"listing_id": listing_id, "embedding": vector}
