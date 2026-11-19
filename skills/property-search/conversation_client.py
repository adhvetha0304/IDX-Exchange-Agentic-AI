import argparse
import json
import sys
import time
import uuid
from pathlib import Path

REQUEST = Path("/workspace/idx-conversation-request.json")
RESPONSE = Path("/workspace/idx-conversation-response.json")
DEMO_SESSION = "idx-local-demo"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("message")
    parser.add_argument("--comps", action="store_true")
    args = parser.parse_args()

    if not 1 <= len(args.message) <= 500:
        raise ValueError("Message must contain 1 to 500 characters.")

    if REQUEST.exists() or RESPONSE.exists():
        raise RuntimeError("Conversation bridge is busy or has a stale response.")

    request_id = uuid.uuid4().hex
    payload = {
        "requestId": request_id,
        "userId": DEMO_SESSION,
        "message": args.message,
        "includeComps": args.comps
    }

    temporary = REQUEST.with_name(REQUEST.name + "." + request_id + ".tmp")

    try:
        with temporary.open("x", encoding="utf-8") as file:
            json.dump(payload, file)
            file.flush()

        if REQUEST.exists() or RESPONSE.exists():
            raise RuntimeError("Conversation bridge became busy.")

        temporary.rename(REQUEST)
    finally:
        temporary.unlink(missing_ok=True)

    deadline = time.monotonic() + 40

    while time.monotonic() < deadline:
        if not REQUEST.exists() and RESPONSE.exists():
            result = json.loads(RESPONSE.read_text(encoding="utf-8"))

            if result.get("requestId") != request_id:
                raise RuntimeError("Response ID mismatch.")

            RESPONSE.unlink()

            if result.get("status") == "error":
                raise RuntimeError(result.get("message", "Conversation request failed."))

            print(json.dumps(result, indent=2))
            return

        time.sleep(0.2)

    raise TimeoutError("Conversation worker did not respond.")

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Conversation client error: {error}", file=sys.stderr)
        sys.exit(1)
