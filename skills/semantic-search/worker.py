import fcntl
import json
import os
import re
import stat
import time
import uuid
from pathlib import Path

from runtime import run_local_search as run_search

WORKSPACE = Path.home() / ".openclaw-idx-internship" / "sandboxes" / "workspace-18a1dc58f08c28157fa44e9a89e4b866"


def validate_request(payload):
    if not isinstance(payload, dict) or set(payload) != {"requestId", "question"}:
        raise ValueError("Invalid request.")

    request_id = payload["requestId"]
    question = payload["question"]

    if not isinstance(request_id, str) or not re.fullmatch("[a-f0-9]{32}", request_id):
        raise ValueError("Invalid request ID.")

    if not isinstance(question, str) or not 5 <= len(question.strip()) <= 500:
        raise ValueError("Invalid question.")

    return request_id, question.strip()


def read_request(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)

    with os.fdopen(fd, "rb") as file:
        info = os.fstat(file.fileno())

        if not stat.S_ISREG(info.st_mode) or info.st_size > 8192:
            raise ValueError("Invalid request file.")

        data = file.read(8193)

        if len(data) > 8192:
            raise ValueError("Request exceeds size limit.")

        return json.loads(data)


def publish_response(path, payload):
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")

    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)

        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(payload, file, default=str, allow_nan=False)

        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def process_request(workspace, search=run_search):
    request = workspace / "idx-semantic-request.json"
    response = workspace / "idx-semantic-response.json"

    if os.path.lexists(response):
        return False

    request_id = None

    try:
        payload = read_request(request)
    except FileNotFoundError:
        return False
    except Exception:
        payload = None

    try:
        if isinstance(payload, dict):
            candidate = payload.get("requestId")

            if isinstance(candidate, str) and re.fullmatch("[a-f0-9]{32}", candidate):
                request_id = candidate

        request_id, question = validate_request(payload)
        result = {"requestId": request_id, **search(question)}

    except Exception:
        result = {
            "requestId": request_id,
            "status": "error",
            "message": "Semantic search is unavailable or the request is invalid."
        }

    publish_response(response, result)
    request.unlink(missing_ok=True)
    return True


def create_search(*, authorized=False):
    if authorized is not True:
        return run_search

    import getpass
    import warnings

    from runtime import INDEX
    from manage_index import make_embedder
    from quota import RequestQuota

    warnings.simplefilter("error", getpass.GetPassWarning)

    if INDEX.is_symlink() or INDEX.parent.is_symlink() or not INDEX.is_file():
        raise RuntimeError("Invalid index path.")

    quota_path = INDEX.parent / "quota.sqlite3"

    if quota_path.is_symlink():
        raise RuntimeError("Invalid quota path.")

    key = getpass.getpass("Existing free-tier IDX Gemini API key: ").strip()

    if not key:
        raise RuntimeError("Missing API key.")

    quota = RequestQuota(quota_path)

    embedder = make_embedder(
        key, quota, "RETRIEVAL_QUERY", authorized=True
    )

    def search(question):
        return run_search(question, embedder)

    return search


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--authorized", action="store_true")
    args = parser.parse_args()

    os.umask(0o077)
    if not WORKSPACE.is_dir() or WORKSPACE.resolve() != WORKSPACE:
        raise RuntimeError("Invalid internship workspace.")

    lock_path = Path(__file__).resolve().parent / ".index" / "worker.lock"
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)

    with os.fdopen(fd, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        search = create_search(authorized=args.authorized)
        mode = "authorized Gemini" if args.authorized else "API-disabled"
        print(f"IDX semantic search worker started in {mode} mode.", flush=True)

        while True:
            process_request(WORKSPACE, search)
            time.sleep(0.3)


if __name__ == "__main__":
    main()
