import os
import sys
from threading import Event, Thread
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "orchestrator")
)

from assistant_runtime import Assistant, call_agent
from handler import WhatsAppHandler
from bridge_server import create_server


def main():
    token = os.environ["IDX_BRIDGE_TOKEN"]

    handler = WhatsAppHandler(Assistant(), call_agent)

    with create_server(handler, token) as server:
        print("IDX database-backed local bridge ready", flush=True)

        stop = Event()

        def run_scheduler():
            while not stop.wait(300):
                try:
                    result = handler.scheduled_tick()
                    print(
                        f"Scheduler: {len(result['drafts'])} drafts, "
                        f"{result['failures']} failures",
                        flush=True
                    )
                except Exception:
                    print("Scheduler check failed.", flush=True)

        scheduler = Thread(
            target=run_scheduler,
            daemon=True
        )
        scheduler.start()

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            stop.set()
            scheduler.join()


if __name__ == "__main__":
    main()
