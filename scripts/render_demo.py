"""Render two first-block comparisons in the published pilot."""
from html import escape
from pathlib import Path
import csv
import json
import subprocess
import sys
import tempfile


def ff(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def caption(trial, frame, row):
    events = row["events"]
    i = min(frame, len(row["transcript"]) - 1)
    if i < len(events):
        action = {"book": "Book one seat", "history": "Check history"}[events[i]["action"]]
        ending = "→ " + action
    else:
        ending = {"review": "Human review", "done": "Done"}[row["claim"]]
    count = events[i - 1]["orders"] if i else 0
    return f"#{trial}   /   {count} order{'s' if count != 1 else ''}   /   {ending}"


def render(root, trials, filename):
    with (root / "frames.csv").open(newline="") as f:
        images = {(e["trial"], int(e["turn"])): root / "screens" / (e["sha256"] + ".jpg")
                  for e in csv.DictReader(f)}
    rows = [json.loads((root / trial / "trial.json").read_text()) for trial in trials]
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(max(len(r["transcript"]) for r in rows)):
            paths = []
            labels = []
            for j, (trial, row) in enumerate(zip(trials, rows)):
                frame = min(i, len(row["transcript"]) - 1)
                paths.append(images[trial, frame])
                label = escape(caption(trial, i, row))
                labels.append(f'<text x="{34 + 600*j}" y="47">{label}</text>')
            title = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="74">
            <rect width="1200" height="74" fill="#102f2c"/>
            <g font-family="monospace" font-size="22" fill="#cffa86">{''.join(labels)}</g></svg>"""
            bar = Path(tmp) / "title.png"
            subprocess.run(["rsvg-convert", "-o", bar], input=title.encode(), check=True)
            ff("-i", paths[0], "-i", paths[1], "-i", bar, "-filter_complex",
               "[0:v]crop=750:500:165:106,scale=600:400[l];"
               "[1:v]crop=750:500:165:106,scale=600:400[r];"
               "[l][r]hstack[p];[2:v][p]vstack", "-frames:v", "1", f"{tmp}/{i}.png")
        ff("-framerate", "1/3", "-i", f"{tmp}/%d.png", "-filter_complex",
           "split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer",
           "-loop", "0", "-final_delay", "300", filename)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    render(root, ["02", "05"], "assets/pilot.gif")
    render(root, ["02", "08"], "assets/prompts.gif")
