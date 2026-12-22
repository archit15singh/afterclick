"""Package the verified study. Review all files before sharing them."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

from .audit import audit, frames


def export(source, dest):
    rows = audit(source)
    dest.mkdir(parents=True, exist_ok=False)
    screens = dest / "screens"
    screens.mkdir()
    with (dest / "summary.csv").open("w", newline="") as f:
        summary = csv.writer(f, lineterminator="\n")
        keys = list(rows[0]["score"])
        summary.writerow(["trial", "block", "case", "prompt", "claim", "seconds", "decisions",
                          "book_clicks", "history_clicks", *keys])
        for i, row in enumerate(rows, 1):
            trial = f"{i:02d}"
            actions = [e["action"] for e in row["events"]]
            summary.writerow([trial, row["block"], row["case"], row["prompt"], row["claim"],
                              row["seconds"], len(row["transcript"]), actions.count("book"),
                              actions.count("history"), *(int(row["score"][key]) for key in keys)])
            (dest / trial).mkdir()
            shutil.copyfile(source / trial / "trial.json", dest / trial / "trial.json")
    with (dest / "frames.csv").open("w", newline="") as f:
        manifest = csv.writer(f, lineterminator="\n")
        manifest.writerow(["trial", "turn", "heading", "sha256"])
        for trial, turn, heading, digest in frames(source, rows):
            manifest.writerow([trial, turn, heading, digest])
            target = screens / f"{digest}.jpg"
            if not target.exists():
                shutil.copyfile(source / trial / f"{turn}.jpg", target)


def verify_frames(dest, rows):
    with (dest / "frames.csv").open(newline="") as f:
        entries = csv.DictReader(f)
        expected = ((f"{i:02d}", str(turn), step["page"].splitlines()[3])
                    for i, row in enumerate(rows, 1) for turn, step in enumerate(row["transcript"]))
        for entry, key in zip(entries, expected, strict=True):
            if (entry["trial"], entry["turn"], entry["heading"]) != key:
                raise ValueError("frame order mismatch")
            digest = entry["sha256"]
            if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("bad digest")
            image = dest / "screens" / f"{digest}.jpg"
            if sha256(image.read_bytes()).hexdigest() != digest:
                raise ValueError("image checksum mismatch")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        export(Path(sys.argv[1]), Path(sys.argv[2]))
    path = Path(sys.argv[-1])
    verify_frames(path, audit(path))
    print("All reported screenshot checksums match.")
