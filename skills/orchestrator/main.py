import json
import sys

from assistant_runtime import Assistant


def main():
    assistant = Assistant()

    for line in sys.stdin:
        message = line.strip()

        if message.lower() == "exit":
            break

        if not message:
            continue

        try:
            result = assistant.handle(message)
        except Exception:
            result = {
                "status": "error",
                "message": "The request could not be processed."
            }

        print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
