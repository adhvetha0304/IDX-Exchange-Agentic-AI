import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "semantic-search"))

from similarity import cosine_similarity


def initialize_index(connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS document_embeddings (
            chunk_id TEXT NOT NULL,
            model TEXT NOT NULL,
            source TEXT NOT NULL,
            start_position INTEGER NOT NULL,
            content TEXT NOT NULL,
            embedding TEXT NOT NULL,
            PRIMARY KEY (chunk_id, model)
        )
    """)
    connection.commit()


def save_chunk(connection, chunk, model, embedding):
    cosine_similarity(embedding, embedding)

    connection.execute("""
        INSERT INTO document_embeddings
        (chunk_id, model, source, start_position, content, embedding)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(chunk_id, model) DO UPDATE SET
            embedding = excluded.embedding
    """, (
        chunk["id"],
        model,
        chunk["source"],
        chunk["start"],
        chunk["text"],
        json.dumps(embedding)
    ))

    connection.commit()


def load_chunk(connection, chunk_id, model):
    row = connection.execute("""
        SELECT embedding FROM document_embeddings
        WHERE chunk_id = ? AND model = ?
    """, (chunk_id, model)).fetchone()

    return json.loads(row[0]) if row else None


def build_index(connection, chunks, model, embedder):
    generated = 0
    cached = 0

    for chunk in chunks:
        if load_chunk(connection, chunk["id"], model) is not None:
            cached += 1
            continue

        embedding = embedder(chunk["text"])
        save_chunk(connection, chunk, model, embedding)
        generated += 1

    return {"generated": generated, "cached": cached}


def retrieve_chunks(connection, question_embedding, model, active_ids):
    ranked = []

    rows = connection.execute("""
        SELECT chunk_id, source, start_position, content, embedding
        FROM document_embeddings
        WHERE model = ?
    """, (model,))

    for chunk_id, source, start, text, embedding in rows:
        if chunk_id not in active_ids:
            continue

        score = cosine_similarity(question_embedding, json.loads(embedding))

        ranked.append({
            "id": chunk_id,
            "source": source,
            "start": start,
            "text": text,
            "score": score
        })

    return sorted(ranked, key=lambda row: (-row["score"], row["id"]))[:4]
