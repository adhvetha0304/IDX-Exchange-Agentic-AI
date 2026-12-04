import os
import signal
import subprocess
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parent.parent
home = Path.home()

env = {
    "HOME": str(home),
    "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin",
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1"
}

keys = {
    "IDX_DB_HOST", "IDX_DB_PORT", "IDX_DB_USER",
    "IDX_DB_PASSWORD", "IDX_DB_NAME"
}

db_env = {}

for line in (root / ".env").read_text().splitlines():
    key, sep, value = line.strip().partition("=")
    if sep and key in keys:
        db_env[key] = value.strip().strip("'\"")

assert keys <= db_env.keys()
assert db_env["IDX_DB_HOST"] in ("localhost", "127.0.0.1", "::1")
assert db_env["IDX_DB_PORT"] == "3307"

python = str(root / ".venv/bin/python")
tsx = str(root / "node_modules/.bin/tsx")

workers = [
    [tsx, "skills/property-search/conversation_worker.ts"],
    [tsx, "skills/market-stats/worker.ts"],
    [python, "-B", "skills/semantic-search/worker.py"],
    [python, "-B", "skills/recommendation/recommendation_worker.py"],
    [python, "-B", "skills/rag/rag_worker.py"]
]

for command in workers:
    assert (root / command[-1]).is_file()
    assert subprocess.run(
        ["pgrep", "-f", command[-1]],
        capture_output=True
    ).returncode == 1

processes = []

try:
    for command in workers:
        processes.append(subprocess.Popen(
            command,
            cwd=root,
            env={**env, **db_env},
            stdout=subprocess.DEVNULL,
            start_new_session=True
        ))

    time.sleep(2)
    assert all(p.poll() is None for p in processes)

    if sys.argv[1:] == ["--bridge"]:
        import re

        token = os.environ.get("IDX_BRIDGE_TOKEN", "")

        if not re.fullmatch(r"[a-f0-9]{64}", token):
            raise ValueError("Valid bridge token required.")

        subprocess.run([
            python, "-B",
            "skills/communication/bridge_live.py"
        ], cwd=root, env={
            **env,
            "IDX_BRIDGE_TOKEN": token
        }, check=True)

        raise SystemExit(0)

    print("IDX Real Estate Assistant")
    print("Local demonstration. Type exit to stop.", flush=True)

    subprocess.run([
        "docker",
        "--host", f"unix://{home}/.colima/idx-secure/docker.sock",
        "exec", "-i",
        "openclaw-sbx-workspace-18a1dc58f08c28157fa44e9a89e4b866",
        "python3", "-B",
        "/workspace/skills/orchestrator/main.py"
    ], env={
        **env,
        "DOCKER_CONFIG": str(home / ".openclaw-idx-internship/docker-config")
    }, check=True)

except KeyboardInterrupt:
    pass

finally:
    for p in processes:
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGTERM)

    for p in processes:
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()

    print("Local workers stopped.")
