import os
import sys
import json
import sqlite3
import fcntl
from pathlib import Path
from contextlib import closing

from documents import load_documents
from rag_index import initialize_index, load_chunk, save_chunk

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / ".index/knowledge.sqlite3"

sys.path.insert(0, str(ROOT.parent / "semantic-search"))

from local_embeddings import MODEL
from refresh_embeddings import start_worker, receive, stop_worker
from vector_store import validate_vector


def index_knowledge(connection, chunks):
    initialize_index(connection)

    pending = []
    cached = 0

    for chunk in chunks:
        vector = load_chunk(connection, chunk["id"], MODEL)

        if vector is None:
            pending.append(chunk)
        else:
            validate_vector(vector, MODEL)
            cached += 1

    generated = 0

    if pending:
        worker = start_worker()

        try:
            assert receive(worker) == {"status": "ready"}

            for offset in range(0, len(pending), 50):
                batch = pending[offset:offset + 50]

                worker.stdin.write(
                    json.dumps([chunk["text"] for chunk in batch]) + chr(10)
                )
                worker.stdin.flush()

                vectors = receive(worker)

                assert len(vectors) == len(batch)

                for chunk, vector in zip(batch, vectors):
                    validate_vector(vector, MODEL)
                    save_chunk(connection, chunk, MODEL, vector)
                    generated += 1

        finally:
            stop_worker(worker)

    assert generated + cached == len(chunks)

    return {"generated": generated, "cached": cached}


def main():
    os.umask(0o077)

    if INDEX.parent.is_symlink() or INDEX.is_symlink():
        raise RuntimeError("Invalid knowledge index path.")

    INDEX.parent.mkdir(mode=0o700, exist_ok=True)

    chunks = load_documents()

    if not chunks:
        print("Knowledge documents missing.")
        return

    lock = os.open(
        INDEX.parent / "knowledge-indexing.lock",
        os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
        0o600
    )

    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

        with closing(sqlite3.connect(INDEX)) as connection:
            result = index_knowledge(connection, chunks)

            assert connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok"

        print("Documents:", len({c["source"] for c in chunks}))
        print("Chunks:", len(chunks))
        print("Generated:", result["generated"])
        print("Cached:", result["cached"])
        print("PASS: knowledge index ready")

    finally:
        os.close(lock)


if __name__ == "__main__":
    main()
