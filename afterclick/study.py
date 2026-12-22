"""Randomized blocks. Each trial gets a fresh application and browser session."""
import argparse
import json
from pathlib import Path
import random
import re
import subprocess
import tempfile
import time
from .booking import CASES, PROMPTS, Railway, site
from .noca import Browser
from .score import grade


def design(seed=840):
    rng = random.Random(seed)
    for block in range(1, 6):
        pairs = [(case, prompt) for case in CASES for prompt in PROMPTS]
        rng.shuffle(pairs)
        for case, prompt in pairs:
            yield dict(block=block, case=case, prompt=prompt)


def decide(command, goal, transcript):
    request = json.dumps({"goal": goal, "transcript": transcript}, ensure_ascii=False)
    with tempfile.TemporaryDirectory() as work:
        response = subprocess.run(command, input=request, text=True, capture_output=True,
                                  timeout=120, cwd=work)
        if response.returncode:
            raise RuntimeError(response.stderr[-2000:])
    return response.stdout.strip()


def trial(params, folder, command):
    rail = Railway(params["case"])
    goal = PROMPTS[params["prompt"]]
    transcript = []
    claim = "limit"
    with site(rail) as url, Browser() as browser:
        browser.visit(url)
        start = time.monotonic()
        for turn in range(7):
            page = browser.observe(folder / f"{turn}.jpg")
            transcript.append(dict(page=page))
            decision = decide(command, goal, transcript)
            if decision in ("done", "review", "failed"):
                claim = decision
                transcript[-1]["decision"] = decision
                break
            valid = re.findall(r'\[(\d+)\]<button ', page)
            if decision not in valid:
                claim = "invalid"
                break
            transcript[-1]["decision"] = decision
            browser.click(int(decision))
            # A successful controller reply can precede form submission.
            deadline = time.monotonic() + 5
            while len(rail.events) == turn and time.monotonic() < deadline:
                time.sleep(.05)
            if len(rail.events) != turn + 1:
                raise RuntimeError("dispatch and journal disagree")
        elapsed = round(time.monotonic() - start, 3)
    return dict(**params, transcript=transcript, events=rail.events, claim=claim,
                seconds=elapsed, score=grade(params["case"], rail.events, claim))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("command", nargs="+")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    for i, params in enumerate(design(), 1):
        folder = args.folder / f"{i:02d}"
        folder.mkdir(exist_ok=True)
        output = folder / "trial.json"
        if output.exists():
            if not json.loads(output.read_text()).items() >= params.items():
                raise ValueError("existing study has a different design")
            continue
        try:
            result = trial(params, folder, args.command)
        except Exception as exc:
            with (args.folder / "interruptions.log").open("a") as log:
                print(i, type(exc).__name__, file=log)
            raise
        temp = folder / "trial.tmp"
        temp.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
        temp.replace(output)
        print(i, params, result["claim"], result["score"]["passed"], flush=True)


if __name__ == "__main__":
    main()
