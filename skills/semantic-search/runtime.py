import os
import sqlite3
from pathlib import Path
from contextlib import closing

from database import connect_database
from service import search_properties
from gemini_embeddings import MODEL as GEMINI_MODEL

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / ".index" / "embeddings.sqlite3"


def load_database_config():
    keys = {
        "IDX_DB_HOST", "IDX_DB_PORT", "IDX_DB_USER",
        "IDX_DB_PASSWORD", "IDX_DB_NAME"
    }

    for key in keys:
        os.environ.pop(key, None)

    for line in (ROOT.parent.parent / ".env").read_text().splitlines():
        key, sep, value = line.strip().partition("=")

        if sep and key in keys:
            value = value.strip()

            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]

            os.environ[key] = value

    if not all(os.environ.get(key) for key in keys):
        raise RuntimeError("IDX database configuration is incomplete.")

    if os.environ["IDX_DB_HOST"] not in ("localhost", "127.0.0.1", "::1"):
        raise RuntimeError("Only the local IDX database is permitted.")

    if os.environ["IDX_DB_PORT"] != "3307":
        raise RuntimeError("Unexpected IDX database port.")


def disabled_embedder(text):
    raise RuntimeError("External embedding requests are disabled.")


def run_search(question, embedder=disabled_embedder, model=GEMINI_MODEL):
    load_database_config()

    if INDEX.is_symlink() or INDEX.parent.is_symlink() or not INDEX.is_file():
        raise RuntimeError("Invalid local embedding index.")

    with closing(connect_database()) as database:
        database.start_transaction(
            consistent_snapshot=True,
            isolation_level="REPEATABLE READ",
            readonly=True
        )

        try:
            with closing(sqlite3.connect(INDEX.as_uri() + "?mode=ro", uri=True)) as store:
                store.execute("BEGIN")
                if model == LOCAL_MODEL:
                    from faiss_search import search_faiss
                    return search_faiss(database, store, question, embedder)
                return search_properties(database, store, question, embedder, model)
        finally:
            database.rollback()


from local_embeddings import MODEL as LOCAL_MODEL
from restricted_embeddings import get_query_embedding


def run_local_search(question):
    return run_search(
        question,
        embedder=get_query_embedding,
        model=LOCAL_MODEL
    )
