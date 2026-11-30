import os
import sys
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent.parent
CACHE = ROOT / ".index/model-cache"


def get_query_embedding(text):
    if not isinstance(text, str) or not 5 <= len(text.strip()) <= 500:
        raise ValueError("Invalid search query.")

    profile = f"""
(version 1)
(allow default)
(deny network*)
(deny file-read* file-write*
    (require-all
        (subpath {json.dumps(str(Path.home()))})
        (require-not (subpath {json.dumps(str(PROJECT))}))))
(deny file-read* file-write* (literal {json.dumps(str(PROJECT / ".env"))}))
(deny file-read* file-write* (literal {json.dumps(str(ROOT / ".index/embeddings.sqlite3"))}))
"""

    env = {
        "PATH": "/usr/bin:/bin:/opt/homebrew/bin",
        "HOME": str(CACHE),
        "HF_HOME": str(CACHE),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1",
        "TOKENIZERS_PARALLELISM": "false",
        "DO_NOT_TRACK": "1"
    }

    script = """
import sys
import json
import socket
from contextlib import redirect_stdout

sys.path.insert(0, sys.argv[1])

try:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
except PermissionError:
    pass
else:
    raise RuntimeError("Network restriction failed.")

from local_embeddings import get_query_embedding

question = json.load(sys.stdin)

with redirect_stdout(sys.stderr):
    vector = get_query_embedding(question)

print(json.dumps(vector))
"""

    result = subprocess.run(
        [
            "/usr/bin/sandbox-exec",
            "-p", profile,
            sys.executable,
            "-B", "-c", script, str(ROOT)
        ],
        input=json.dumps(text),
        text=True,
        stdout=subprocess.PIPE,
        env=env,
        timeout=120,
        check=True
    )

    return json.loads(result.stdout)
