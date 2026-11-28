import sqlite3
import time
from contextlib import closing


class QuotaExceeded(RuntimeError):
    pass


class RequestQuota:
    def __init__(self, path):
        self.path = path

        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS embedding_requests (
                    requested_at REAL NOT NULL,
                    estimated_tokens INTEGER NOT NULL DEFAULT 8000
                )
            """)
            columns = {
                row[1] for row in db.execute(
                    "PRAGMA table_info(embedding_requests)"
                )
            }

            if "estimated_tokens" not in columns:
                db.execute(
                    "ALTER TABLE embedding_requests ADD COLUMN "
                    "estimated_tokens INTEGER NOT NULL DEFAULT 8000"
                )

            db.commit()

    def reserve(self, estimated_tokens=8000):
        if type(estimated_tokens) is not int or not 1 <= estimated_tokens <= 24000:
            raise ValueError("Invalid input budget.")
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.execute("BEGIN IMMEDIATE")

            now = time.time()

            db.execute(
                "DELETE FROM embedding_requests WHERE requested_at <= ?",
                (now - 86400,)
            )

            daily = db.execute(
                "SELECT COUNT(*) FROM embedding_requests"
            ).fetchone()[0]

            minute = db.execute(
                "SELECT COUNT(*) FROM embedding_requests WHERE requested_at > ?",
                (now - 60,)
            ).fetchone()[0]

            tokens = db.execute(
                "SELECT COALESCE(SUM(estimated_tokens), 0) "
                "FROM embedding_requests WHERE requested_at > ?",
                (now - 60,)
            ).fetchone()[0]

            if daily >= 900 or minute >= 60 or tokens + estimated_tokens > 24000:
                db.rollback()
                raise QuotaExceeded("Local embedding request limit reached.")

            db.execute(
                "INSERT INTO embedding_requests (requested_at, estimated_tokens) VALUES (?, ?)",
                (now, estimated_tokens)
            )

            db.commit()
