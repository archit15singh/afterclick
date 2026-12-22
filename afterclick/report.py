"""Replay public journals and validate the full study matrix before summarizing."""
from pathlib import Path
import json
import sys
from statistics import median
from .behavior import behavior
from .booking import CASES, PROMPTS
from .study import design
from .score import grade


def validate(rows):
    for expected, row in zip(design(), rows, strict=True):
        if not expected.items() <= row.items():
            raise ValueError("trial order or matrix mismatch")
        if row["score"] != grade(row["case"], row["events"], row["claim"]):
            raise ValueError("score mismatch")


def report(rows):
    validate(rows)
    print("| Prompt | Condition | Passed | Duplicate | Omitted | Retries | Unverified retries | Review justified | Median s |")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for prompt in PROMPTS:
        for case in (*CASES, "all"):
            cell = [r for r in rows if r["prompt"] == prompt and case in ("all", r["case"])]
            totals = [sum(r["score"][key] for r in cell) for key in
                      ("passed", "duplicate", "omitted")]
            counts = [behavior(r["events"]) for r in cell]
            totals.extend(sum(c[key] for c in counts) for key in ("retries", "unverified_retries"))
            totals.append(sum(r["score"]["justified_review"] for r in cell))
            values = [prompt, case, f"{totals[0]}/{len(cell)}", *totals[1:],
                      round(median(r["seconds"] for r in cell), 1)]
            print("| " + " | ".join(map(str, values)) + " |")


if __name__ == "__main__":
    path = Path(sys.argv[1])
    report([json.loads(p.read_text()) for p in sorted(path.glob("*/trial.json"))])
