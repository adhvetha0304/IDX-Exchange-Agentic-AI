import sqlite3
from pathlib import Path
from contextlib import closing

from documents import load_documents
from rag_service import answer_question, disabled_model

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / ".index" / "knowledge.sqlite3"
MODEL = "gemini-embedding-001"


def run_rag(question, embedder=disabled_model, generator=disabled_model):
    if INDEX.parent.is_symlink() or INDEX.is_symlink() or not INDEX.is_file():
        raise RuntimeError("Invalid knowledge index.")

    chunks = load_documents()

    with closing(sqlite3.connect(INDEX.as_uri() + "?mode=ro", uri=True)) as connection:
        connection.execute("BEGIN")

        return answer_question(
            connection, question, chunks, MODEL,
            embedder, generator
        )
