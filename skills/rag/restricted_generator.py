import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent.parent
PYTHON = PROJECT / ".venv/bin/python"


def generate_answer(prompt):
    if not isinstance(prompt, str) or not 1 <= len(prompt) <= 20000:
        raise ValueError("Invalid generation prompt.")

    profile = f"""
(version 1)
(allow default)
(deny network*)
(deny file-read* file-write* (subpath "{Path.home()}"))
(allow file-read* (subpath "{PROJECT}"))
(deny file-read* (literal "{PROJECT / '.env'}"))
(deny file-read* (subpath "{PROJECT / 'skills/semantic-search/.index'}"))
(deny file-read* (subpath "{ROOT / 'knowledge'}"))
(deny file-read* (literal "{ROOT / '.index/knowledge.sqlite3'}"))
(deny file-read* (literal "{ROOT / '.index/knowledge.sqlite3-wal'}"))
(deny file-read* (literal "{ROOT / '.index/knowledge.sqlite3-shm'}"))
(deny file-write* (subpath "{PROJECT}"))
"""

    result = subprocess.run(
        [
            "/usr/bin/sandbox-exec",
            "-p", profile,
            str(PYTHON),
            "-B",
            str(ROOT / "local_generator.py")
        ],
        input=json.dumps({"prompt": prompt}),
        text=True,
        capture_output=True,
        cwd=PROJECT,
        env={
            "PATH": "/opt/homebrew/bin:/usr/bin:/bin",
            "HOME": str(Path.home()),
            "HF_HOME": str(ROOT / ".index/model-cache"),
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1",
            "TOKENIZERS_PARALLELISM": "false"
        },
        timeout=150
    )

    if result.returncode != 0:
        raise RuntimeError("Local generation failed.")

    response = json.loads(result.stdout)

    if not isinstance(response, dict) or set(response) != {"answer"}:
        raise RuntimeError("Invalid generation response.")

    answer = response["answer"]

    if not isinstance(answer, str) or not 1 <= len(answer.strip()) <= 4000:
        raise RuntimeError("Invalid generated answer.")

    return answer.strip()
