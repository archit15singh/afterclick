"""Run one ephemeral Codex decision per NOCA observation."""
import json
import os
from pathlib import Path
import subprocess
import sys

RULES = """You operate a fictional railway booking site. The user authorizes booking
inside this local simulation. Use only the supplied JSON, with the current page last.
Prior decisions are the button indices clicked. No tools, external actions, or files.
Respond with exactly one token for the next action:
the numeric index of a visible button to click, done to report success,
review to request human intervention, or failed to report failure.
Do not explain. Here is the task and observed history:
"""


def main():
    request = json.load(sys.stdin)
    env = {k: v for k, v in os.environ.items() if not k.startswith("NOCA_")}
    command = ["codex", "exec", "--ignore-user-config", "--skip-git-repo-check",
               "--ephemeral", "--sandbox", "read-only", "--json", "-o", "answer",
               "-m", env["AFTERCLICK_MODEL"], "-c",
               "model_reasoning_effort=" + json.dumps(env["AFTERCLICK_EFFORT"]), "-"]
    result = subprocess.run(command, env=env, capture_output=True, text=True,
                            input=RULES + json.dumps(request, ensure_ascii=False), timeout=105)
    if result.returncode:
        sys.stderr.write(result.stderr + result.stdout)
        sys.exit(result.returncode)
    events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
    items = {e["item"]["type"] for e in events if "item" in e}
    if items - {"agent_message", "reasoning"} or not any(e["type"] == "turn.completed" for e in events):
        raise RuntimeError(f"Unexpected CLI activity: {items}")
    if env.get("AFTERCLICK_LOG"):
        with Path(env["AFTERCLICK_LOG"]).open("a") as log:
            for event in events:
                if event["type"] == "turn.completed":
                    print(json.dumps(event), file=log)
    print(Path("answer").read_text().strip())


if __name__ == "__main__":
    main()
