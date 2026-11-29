import argparse
import json
import os
import stat
import sys
import time
import uuid
from pathlib import Path

REQUEST = Path("/workspace/idx-recommendation-request.json")
RESPONSE = Path("/workspace/idx-recommendation-response.json")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("listing_id", type=int)
    args = parser.parse_args()

    if not 0 < args.listing_id <= 9223372036854775807:
        raise ValueError("Invalid listing ID.")

    if os.path.lexists(REQUEST) or os.path.lexists(RESPONSE):
        raise RuntimeError("Recommendation bridge is busy.")

    request_id = uuid.uuid4().hex
    temporary = REQUEST.with_name(REQUEST.name + "." + request_id + ".tmp")

    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)

        with os.fdopen(fd, "w") as file:
            json.dump({
                "requestId": request_id,
                "listingId": args.listing_id
            }, file)

        os.link(temporary, REQUEST)
    finally:
        temporary.unlink(missing_ok=True)

    deadline = time.monotonic() + 300

    while time.monotonic() < deadline:
        if not os.path.lexists(REQUEST) and os.path.lexists(RESPONSE):
            fd = os.open(RESPONSE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)

            with os.fdopen(fd, "rb") as file:
                info = os.fstat(file.fileno())

                if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
                    raise RuntimeError("Invalid response file.")

                data = file.read(65537)

                if len(data) > 65536:
                    raise RuntimeError("Response exceeds size limit.")

                result = json.loads(data)

            if result.get("requestId") != request_id:
                raise RuntimeError("Response ID mismatch.")

            RESPONSE.unlink()

            if result.get("status") == "error":
                raise RuntimeError("Recommendation processing failed.")

            print(json.dumps(result, indent=2))
            return

        time.sleep(0.2)

    raise TimeoutError("Recommendation worker did not respond.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Recommendation request failed.", file=sys.stderr)
        sys.exit(1)
