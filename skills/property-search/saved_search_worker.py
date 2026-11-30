import os
import sys
import time
import subprocess
import fcntl
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = Path.home() / ".openclaw-idx-internship/sandboxes/workspace-18a1dc58f08c28157fa44e9a89e4b866"

REQUEST = WORKSPACE / "idx-search-request.json"
RESPONSE = WORKSPACE / "idx-search-response.json"

sys.path.insert(0, str(ROOT / "skills/semantic-search"))

from runtime import load_database_config


def main():
    os.umask(0o077)
    load_database_config()

    environment = {
        "PATH": "/opt/homebrew/bin:/usr/bin:/bin",
        "HOME": str(Path.home())
    }

    for key in [
        "IDX_DB_HOST", "IDX_DB_PORT", "IDX_DB_USER",
        "IDX_DB_PASSWORD", "IDX_DB_NAME"
    ]:
        environment[key] = os.environ[key]

    lock_path = ROOT / "skills/property-search/.saved-search.lock"

    descriptor = os.open(
        lock_path,
        os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
        0o600
    )

    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)

        print("Saved-search worker ready.", flush=True)

        while True:
            if REQUEST.is_symlink() or RESPONSE.is_symlink():
                raise RuntimeError("Unexpected bridge file.")

            if REQUEST.is_file() and not RESPONSE.exists():
                result = subprocess.run(
                    [
                        str(ROOT / "node_modules/.bin/tsx"),
                        str(ROOT / "skills/property-search/bridge.ts")
                    ],
                    cwd=ROOT,
                    env=environment,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=20
                )

                if result.returncode != 0:
                    raise RuntimeError("Property search failed.")

                if not RESPONSE.is_file() or RESPONSE.is_symlink():
                    raise RuntimeError("Invalid search response.")

                REQUEST.unlink()

                print("Search processed.", flush=True)

            time.sleep(0.2)

    finally:
        os.close(descriptor)


if __name__ == "__main__":
    main()
