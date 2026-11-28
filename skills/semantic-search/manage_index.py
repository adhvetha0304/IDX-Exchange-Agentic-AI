import argparse
import getpass
import json
import os
import sqlite3
import warnings
from contextlib import closing

from runtime import INDEX, load_database_config, run_search
from database import connect_database
from indexer import build_index, inspect_coverage
from gemini_embeddings import MODEL, get_embedding
from quota import RequestQuota


def make_embedder(key, quota, task, *, authorized=False):
    if authorized is not True:
        raise RuntimeError("IDX data-processing authorization required.")

    def embed(text):
        cleaned = text.replace("\\n", " ").strip()[:8000]
        estimated_tokens = len(cleaned.encode("utf-8")) + 256
        quota.reserve(estimated_tokens)

        return get_embedding(
            text, key, task, authorized=True
        )

    return embed


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "action", choices=["status", "index", "search"]
    )

    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--query")
    parser.add_argument("--authorized", action="store_true")

    args = parser.parse_args()

    if not 1 <= args.limit <= 900:
        parser.error("Limit must be between 1 and 900.")

    if args.action == "search":
        if not args.query or not 5 <= len(args.query) <= 500:
            parser.error("A query of 5 to 500 characters is required.")

    if args.action != "status" and not args.authorized:
        parser.error("External processing requires IDX authorization.")

    os.umask(0o077)

    if INDEX.is_symlink() or INDEX.parent.is_symlink() or not INDEX.is_file():
        raise RuntimeError("Invalid local index path.")

    key = None
    quota = None

    if args.action != "status":
        warnings.simplefilter("error", getpass.GetPassWarning)

        key = getpass.getpass(
            "Existing free-tier IDX Gemini API key: "
        ).strip()

        if not key:
            raise RuntimeError("Missing API key.")

        quota_path = INDEX.parent / "quota.sqlite3"

        if quota_path.is_symlink():
            raise RuntimeError("Invalid quota database path.")

        quota = RequestQuota(quota_path)

    if args.action == "search":
        embedder = make_embedder(
            key, quota, "RETRIEVAL_QUERY", authorized=True
        )

        print(json.dumps(
            run_search(args.query, embedder, MODEL),
            indent=2,
            default=str
        ))

        return

    load_database_config()

    with closing(connect_database()) as database:
        database.start_transaction(
            consistent_snapshot=True,
            isolation_level="REPEATABLE READ",
            readonly=True
        )

        try:
            target = INDEX.as_uri()

            if args.action == "status":
                target += "?mode=ro"
            else:
                target += "?mode=rw"

            with closing(sqlite3.connect(target, uri=True)) as store:
                if args.action == "status":
                    result = inspect_coverage(database, store, MODEL)
                else:
                    embedder = make_embedder(
                        key, quota, "RETRIEVAL_DOCUMENT",
                        authorized=True
                    )

                    result = build_index(
                        database, store, embedder, MODEL,
                        max_generated=args.limit
                    )

                print(json.dumps(result, indent=2, default=str))

        finally:
            database.rollback()


if __name__ == "__main__":
    main()
