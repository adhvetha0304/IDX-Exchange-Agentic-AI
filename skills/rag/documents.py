from pathlib import Path
import hashlib

CHUNK_SIZE = 600
OVERLAP = 100
KNOWLEDGE = Path(__file__).resolve().parent / "knowledge"


def chunk_document(text, source):
    text = text.strip()
    chunks = []

    if not text:
        return chunks

    start = 0

    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        content = text[start:end]

        chunk_id = hashlib.sha256(
            f"{source}:{start}:{content}".encode("utf-8")
        ).hexdigest()

        chunks.append({
            "id": chunk_id,
            "source": source,
            "start": start,
            "text": content
        })

        if end == len(text):
            break

        start = end - OVERLAP

    return chunks


def load_documents():
    if KNOWLEDGE.is_symlink() or not KNOWLEDGE.is_dir():
        raise RuntimeError("Invalid knowledge directory.")

    chunks = []

    for path in sorted(KNOWLEDGE.iterdir()):
        if path.is_symlink():
            continue

        if not path.is_file():
            continue

        if path.suffix.lower() not in {".txt", ".md"}:
            continue

        if path.stat().st_size > 5000000:
            raise ValueError("Knowledge document is too large.")

        text = path.read_text(encoding="utf-8")
        chunks.extend(chunk_document(text, path.name))

    return chunks
