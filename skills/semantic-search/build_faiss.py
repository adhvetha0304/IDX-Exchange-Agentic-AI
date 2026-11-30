import os
import hashlib
import sqlite3
import tempfile
import fcntl
from pathlib import Path
from contextlib import closing

import numpy as np
import faiss

from runtime import load_database_config, INDEX
from database import connect_database
from indexer import iter_active_listings
from listing_text import build_listing_text
from vector_store import load_embedding
from local_embeddings import MODEL, DIMENSIONS
from faiss_search import INDEX_PATH


def build_index():
    os.umask(0o077)

    if not INDEX.is_file() or INDEX.is_symlink() or INDEX.parent.is_symlink():
        raise RuntimeError("Invalid embedding database.")

    if INDEX_PATH.is_symlink():
        raise RuntimeError("Invalid FAISS index path.")

    lock = os.open(
        INDEX.parent / "local-indexing.lock",
        os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
        0o600
    )

    temporary = None

    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        load_database_config()

        index = faiss.IndexIDMap2(faiss.IndexFlatIP(DIMENSIONS))
        seen = set()
        ids = []
        vectors = []

        def flush():
            if not ids:
                return

            matrix = np.asarray(vectors, dtype="float32")

            assert matrix.shape == (len(ids), DIMENSIONS)
            assert np.isfinite(matrix).all()
            assert np.allclose(
                np.linalg.norm(matrix, axis=1), 1, atol=1e-5
            )

            index.add_with_ids(
                matrix, np.asarray(ids, dtype="int64")
            )

            ids.clear()
            vectors.clear()

        with closing(connect_database()) as database:
            database.start_transaction(
                consistent_snapshot=True,
                isolation_level="REPEATABLE READ",
                readonly=True
            )

            try:
                with closing(sqlite3.connect(
                    INDEX.as_uri() + "?mode=ro", uri=True
                )) as store:
                    store.execute("BEGIN")

                    for row in iter_active_listings(
                        database, batch_size=50
                    ):
                        listing_id = int(row["id"])

                        assert 0 < listing_id < 2**63
                        assert listing_id not in seen

                        digest = hashlib.sha256(
                            build_listing_text(row).encode()
                        ).hexdigest()

                        vector = load_embedding(
                            store, listing_id, MODEL, digest
                        )

                        if vector is None:
                            raise RuntimeError(
                                "Missing or stale embedding."
                            )

                        seen.add(listing_id)
                        ids.append(listing_id)
                        vectors.append(vector)

                        if len(ids) == 50:
                            flush()

                    flush()
            finally:
                database.rollback()

        assert len(seen) > 0
        assert index.ntotal == len(seen)

        fd, name = tempfile.mkstemp(
            prefix="faiss-", dir=INDEX.parent
        )

        os.close(fd)
        temporary = Path(name)

        faiss.write_index(index, str(temporary))

        restored = faiss.read_index(str(temporary))

        assert restored.d == DIMENSIONS
        assert restored.ntotal == len(seen)
        assert set(
            faiss.vector_to_array(restored.id_map).tolist()
        ) == seen

        assert temporary.stat().st_mode & 0o777 == 0o600

        os.replace(temporary, INDEX_PATH)
        temporary = None

        print("Indexed listings:", restored.ntotal)
        print("PASS: FAISS index rebuilt")

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

        os.close(lock)


if __name__ == "__main__":
    build_index()
