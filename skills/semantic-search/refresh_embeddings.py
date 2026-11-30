import os
import sys
import json
import sqlite3
import hashlib
import subprocess
import fcntl
import select
from pathlib import Path
from contextlib import closing

from runtime import load_database_config, INDEX
from database import connect_database, fetch_active_listings
from listing_text import build_listing_text
from vector_store import load_embedding, save_embedding
from local_embeddings import MODEL

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent.parent
CACHE = ROOT / ".index/model-cache"


def start_worker():
    profile = f"""
(version 1)
(allow default)
(deny network*)
(deny file-read* file-write*
    (require-all
        (subpath {json.dumps(str(Path.home()))})
        (require-not (subpath {json.dumps(str(PROJECT))}))))
(deny file-read* file-write* (literal {json.dumps(str(PROJECT / ".env"))}))
(deny file-read* file-write* (literal {json.dumps(str(INDEX))}))
"""

    env = {
        "PATH": "/usr/bin:/bin:/opt/homebrew/bin",
        "HOME": str(CACHE),
        "HF_HOME": str(CACHE),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1",
        "TOKENIZERS_PARALLELISM": "false",
        "DO_NOT_TRACK": "1"
    }

    script = """
import sys
import json
import socket
from contextlib import redirect_stdout

sys.path.insert(0, sys.argv[1])

try:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
except PermissionError:
    pass
else:
    raise RuntimeError("Network restriction failed.")

from local_embeddings import load_model, embed_batch

with redirect_stdout(sys.stderr):
    load_model()

print(json.dumps({"status": "ready"}), flush=True)

for line in sys.stdin:
    texts = json.loads(line)

    if texts is None:
        break

    with redirect_stdout(sys.stderr):
        vectors = embed_batch(texts)

    print(json.dumps(vectors.tolist()), flush=True)
"""

    return subprocess.Popen(
        [
            "/usr/bin/sandbox-exec", "-p", profile,
            sys.executable, "-B", "-u", "-c",
            script, str(ROOT)
        ],
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        bufsize=1
    )


def receive(worker):
    ready, _, _ = select.select(
        [worker.stdout], [], [], 180
    )

    if not ready:
        raise TimeoutError("Embedding worker timed out.")

    line = worker.stdout.readline()

    if not line:
        raise RuntimeError("Embedding worker stopped.")

    return json.loads(line)


def stop_worker(worker):
    try:
        if worker.poll() is None:
            worker.stdin.write("null\\n")
            worker.stdin.flush()
            worker.wait(timeout=10)
    except (BrokenPipeError, subprocess.TimeoutExpired):
        worker.kill()
        worker.wait()
    finally:
        worker.stdin.close()
        worker.stdout.close()


def refresh():
    os.umask(0o077)

    assert INDEX.is_file()
    assert not INDEX.is_symlink()
    assert not INDEX.parent.is_symlink()

    lock = os.open(
        INDEX.parent / "local-indexing.lock",
        os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
        0o600
    )

    worker = None
    generated = 0
    cached = 0
    processed = 0
    after_id = 0

    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        load_database_config()

        with closing(connect_database()) as database:
            database.start_transaction(
                consistent_snapshot=True,
                isolation_level="REPEATABLE READ",
                readonly=True
            )

            try:
                with closing(sqlite3.connect(INDEX)) as store:
                    while True:
                        rows = fetch_active_listings(
                            database, after_id, 50
                        )

                        if not rows:
                            break

                        pending = []

                        for row in rows:
                            text = build_listing_text(row)
                            digest = hashlib.sha256(
                                text.encode()
                            ).hexdigest()

                            vector = load_embedding(
                                store, row["id"], MODEL, digest
                            )

                            if vector is None:
                                pending.append(
                                    (row["id"], text, digest)
                                )
                            else:
                                cached += 1

                        if pending:
                            if worker is None:
                                worker = start_worker()
                                assert receive(worker) == {
                                    "status": "ready"
                                }

                            worker.stdin.write(
                                json.dumps(
                                    [item[1] for item in pending]
                                ) + "\\n"
                            )

                            worker.stdin.flush()
                            vectors = receive(worker)

                            assert len(vectors) == len(pending)

                            for item, vector in zip(pending, vectors):
                                save_embedding(
                                    store, item[0], MODEL,
                                    item[2], vector
                                )

                                generated += 1

                        processed += len(rows)

                        assert rows[-1]["id"] > after_id
                        after_id = rows[-1]["id"]

                        if processed % 5000 == 0:
                            print(
                                "Processed:", processed,
                                "Generated:", generated,
                                "Cached:", cached,
                                flush=True
                            )

                    assert processed > 0
                    assert processed == generated + cached
                    assert store.execute(
                        "PRAGMA integrity_check"
                    ).fetchone()[0] == "ok"

            finally:
                database.rollback()

        print("Active listings:", processed)
        print("New embeddings:", generated)
        print("Cached embeddings:", cached)
        print("PASS: local embedding refresh")

    finally:
        try:
            if worker is not None:
                stop_worker(worker)
        finally:
            os.close(lock)


if __name__ == "__main__":
    refresh()
