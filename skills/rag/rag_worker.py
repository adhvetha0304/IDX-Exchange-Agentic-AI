import sys
import os
import time
import fcntl
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "semantic-search"))

from worker import read_request, publish_response, WORKSPACE
from rag_runtime import run_rag, INDEX


def process_request(workspace, answer=run_rag):
    request = workspace / "idx-rag-request.json"
    response = workspace / "idx-rag-response.json"

    if not os.path.lexists(request) or os.path.lexists(response):
        return False

    request_id = None

    try:
        payload = read_request(request)
        if not isinstance(payload, dict) or set(payload) != {"requestId", "question"}:
            raise ValueError("Invalid request.")

        if not isinstance(payload["requestId"], str) or not re.fullmatch(r"[a-f0-9]{32}", payload["requestId"]):
            raise ValueError("Invalid request ID.")

        request_id = payload["requestId"]
        question = payload["question"]

        if not isinstance(question, str) or not 5 <= len(question.strip()) <= 500:
            raise ValueError("Invalid question.")

        result = answer(question.strip())
        result = {"requestId": request_id, **result}

    except Exception:
        result = {
            "requestId": request_id,
            "status": "error",
            "message": "RAG request could not be processed."
        }

    publish_response(response, result)
    request.unlink(missing_ok=True)

    return True


def main():
    if WORKSPACE.is_symlink() or not WORKSPACE.is_dir():
        raise RuntimeError("Invalid internship workspace.")

    if INDEX.parent.is_symlink() or not INDEX.parent.is_dir():
        raise RuntimeError("Invalid knowledge index directory.")

    lock = INDEX.parent / "rag-worker.lock"

    fd = os.open(
        lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600
    )

    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

        print("RAG worker started.", flush=True)

        while True:
            process_request(WORKSPACE)
            time.sleep(0.3)

    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
