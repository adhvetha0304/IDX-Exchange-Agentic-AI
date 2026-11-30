import json
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "orchestrator")
)

from assistant_runtime import Assistant, call_agent
from handler import WhatsAppHandler


def process_message(handler, request):
    if not isinstance(request, dict):
        return "Invalid message."

    if set(request) != {"userId", "message"}:
        return "Invalid message."

    return handler.handle(
        request["message"], request["userId"]
    )


def run(handler, input_stream, output_stream):
    for line in input_stream:
        if line.strip() == "exit":
            break

        try:
            if len(line) > 8192:
                raise ValueError("Invalid request size.")

            request = json.loads(line)
            response = process_message(handler, request)

        except (ValueError, TypeError):
            response = "Invalid message."

        print(
            json.dumps(
                {"response": response, "sent": False},
                ensure_ascii=False
            ),
            file=output_stream,
            flush=True
        )


def main():
    handler = WhatsAppHandler(Assistant(), call_agent)
    run(handler, sys.stdin, sys.stdout)


if __name__ == "__main__":
    main()
