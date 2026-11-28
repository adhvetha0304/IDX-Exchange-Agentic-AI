import argparse
import json
import os
import stat
import time
import uuid
from pathlib import Path


def search(question, workspace=Path("/workspace")):
    if not isinstance(question, str) or not 5 <= len(question.strip()) <= 500:
        raise ValueError("Question must contain 5 to 500 characters.")

    request = workspace / "idx-semantic-request.json"
    response = workspace / "idx-semantic-response.json"

    if os.path.lexists(request) or os.path.lexists(response):
        raise RuntimeError("Semantic search bridge is busy.")

    request_id = uuid.uuid4().hex
    temporary = request.with_name(request.name + "." + request_id + ".tmp")

    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)

        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump({"requestId": request_id, "question": question.strip()}, file)

        os.link(temporary, request)
    finally:
        temporary.unlink(missing_ok=True)

    deadline = time.monotonic() + 120

    while time.monotonic() < deadline:
        if not os.path.lexists(request) and os.path.lexists(response):
            fd = os.open(response, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)

            with os.fdopen(fd, "rb") as file:
                info = os.fstat(file.fileno())

                if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
                    raise RuntimeError("Invalid semantic response.")

                data = file.read(65537)

                if len(data) > 65536:
                    raise RuntimeError("Semantic response exceeds size limit.")

                result = json.loads(data)

            if result.get("requestId") != request_id:
                raise RuntimeError("Semantic response ID mismatch.")

            response.unlink()
            return result

        time.sleep(0.2)

    raise TimeoutError("Semantic search worker did not respond.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    args = parser.parse_args()

    try:
        print(json.dumps(search(args.question), indent=2))
    except Exception:
        raise SystemExit("Semantic search client failed.")
