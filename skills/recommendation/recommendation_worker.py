import fcntl
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "semantic-search"))

from worker import read_request, publish_response, WORKSPACE
from recommendation_runtime import run_recommendation


def validate_request(payload):
    if not isinstance(payload, dict) or set(payload) != {"requestId", "listingId"}:
        raise ValueError("Invalid request.")

    request_id = payload["requestId"]
    listing_id = payload["listingId"]

    if not isinstance(request_id, str) or not re.fullmatch("[a-f0-9]{32}", request_id):
        raise ValueError("Invalid request ID.")

    if type(listing_id) is not int or not 0 < listing_id <= 9223372036854775807:
        raise ValueError("Invalid listing ID.")

    return request_id, listing_id


def process_request(workspace, recommend=run_recommendation):
    request = workspace / "idx-recommendation-request.json"
    response = workspace / "idx-recommendation-response.json"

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

        request_id, listing_id = validate_request(payload)
        result = {"requestId": request_id, **recommend(listing_id)}

    except Exception:
        result = {
            "requestId": request_id,
            "status": "error",
            "message": "Recommendation request failed."
        }

    publish_response(response, result)
    request.unlink(missing_ok=True)
    return True


def main():
    if not WORKSPACE.is_dir() or WORKSPACE.resolve() != WORKSPACE:
        raise RuntimeError("Invalid internship workspace.")

    lock_path = Path(__file__).resolve().parent.parent / "semantic-search" / ".index" / "recommendation-worker.lock"
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)

    with os.fdopen(fd, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print("IDX recommendation worker started.", flush=True)

        while True:
            process_request(WORKSPACE)
            time.sleep(0.3)


if __name__ == "__main__":
    main()
