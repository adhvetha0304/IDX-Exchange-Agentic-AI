import sqlite3
import sys
from pathlib import Path
from contextlib import closing

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "semantic-search"))

from runtime import load_database_config, INDEX
from database import connect_database
from recommendation_service import recommend_properties


def run_recommendation(listing_id):
    load_database_config()

    if INDEX.is_symlink() or INDEX.parent.is_symlink() or not INDEX.is_file():
        raise RuntimeError("Invalid local embedding index.")

    with closing(connect_database()) as connection:
        connection.start_transaction(
            consistent_snapshot=True,
            isolation_level="REPEATABLE READ",
            readonly=True
        )

        try:
            with closing(sqlite3.connect(INDEX.as_uri() + "?mode=ro", uri=True)) as store:
                store.execute("BEGIN")
                return recommend_properties(connection, store, listing_id, model=LOCAL_MODEL)
        finally:
            connection.rollback()

from local_embeddings import MODEL as LOCAL_MODEL
