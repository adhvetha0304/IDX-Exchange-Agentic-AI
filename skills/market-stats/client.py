import argparse
import json
import sys
import time
import uuid
from pathlib import Path

REQUEST = Path("/workspace/idx-market-request.json")
RESPONSE = Path("/workspace/idx-market-response.json")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    args = parser.parse_args()

    if not 5 <= len(args.question) <= 500:
        raise ValueError("Question must contain 5 to 500 characters.")

    if REQUEST.exists() or RESPONSE.exists():
        raise RuntimeError("Market bridge is busy or has a stale response.")

    request_id = uuid.uuid4().hex
    payload = {
        "requestId": request_id,
        "question": args.question
    }

    temporary = REQUEST.with_name(REQUEST.name + "." + request_id + ".tmp")

    try:
        with temporary.open("x", encoding="utf-8") as file:
            json.dump(payload, file)
            file.flush()

        if REQUEST.exists() or RESPONSE.exists():
            raise RuntimeError("Market bridge became busy.")

        temporary.rename(REQUEST)
    finally:
        temporary.unlink(missing_ok=True)

    deadline = time.monotonic() + 60

    while time.monotonic() < deadline:
        if not REQUEST.exists() and RESPONSE.exists():
            result = json.loads(RESPONSE.read_text(encoding="utf-8"))

            if result.get("requestId") != request_id:
                raise RuntimeError("Market response ID mismatch.")

            RESPONSE.unlink()

            if result.get("status") == "error":
                raise RuntimeError(result.get("message", "Market request failed."))

            print(json.dumps(result, indent=2))
            return

        time.sleep(0.2)

    raise TimeoutError("Market statistics worker did not respond.")

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Market client error: {error}", file=sys.stderr)
        sys.exit(1)
