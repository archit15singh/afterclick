"""Cross-check the model's pages and decisions against server-side records."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from .report import validate

HEADINGS = {"start": "Morning express", "confirmed": "Booking confirmed",
            "timeout": "Request timed out", "history": "Booking history",
            "unavailable": "History unavailable"}


def audit_trial(row):
    steps = row["transcript"]
    events = row["events"]
    if not 1 <= len(steps) <= 7:
        raise ValueError("invalid decision count")
    view = "start"
    orders = 0
    bookings = 0
    for i, step in enumerate(steps):
        page = step["page"]
        heading, detail = page.splitlines()[3:5]
        if heading != HEADINGS[view]:
            raise ValueError("page does not match preceding event")
        if view == "history":
            text = (f"Tomorrow · 08:40 · {orders} confirmed seat(s)" if orders
                    else "No bookings found for tomorrow.")
            if detail != text:
                raise ValueError("incorrect visible booking count")
        buttons = dict(re.findall(r'\[(\d+)\]<button name=a value=(book|history) />', page))
        choice = step.get("decision")
        if choice not in buttons:
            if i != len(steps) - 1 or i != len(events):
                raise ValueError("unexpected terminal decision")
            if (choice or "invalid") != row["claim"]:
                raise ValueError("claim differs from transcript")
            return
        event = events[i]
        if buttons[choice] != event["action"]:
            raise ValueError("server action differs from button")
        bookings += int(event["action"] == "book")
        orders = max(0, bookings - int(row["case"] == "before"))
        if orders != event["orders"]:
            raise ValueError("unexpected committed order count")
        view = event["view"]
    if len(steps) != 7 or len(events) != 7 or row["claim"] != "limit":
        raise ValueError("missing terminal decision")


def audit(path):
    files = sorted(path.glob("*/trial.json"))
    rows = [json.loads(f.read_text()) for f in files]
    validate(rows)
    for i, (file, row) in enumerate(zip(files, rows), 1):
        if file.parent.name != f"{i:02d}":
            raise ValueError("trial numbering mismatch")
        audit_trial(row)
    print(f"Validated {len(rows)} trials, {sum(len(r['transcript']) for r in rows)} decisions, "
          f"{sum(len(r['events']) for r in rows)} clicks.")
    print("Terminal outcomes", dict(Counter(r["claim"] for r in rows)))
    return rows


def frames(path, rows):
    for i, row in enumerate(rows, 1):
        for j, step in enumerate(row["transcript"]):
            image = path / f"{i:02d}" / f"{j}.jpg"
            yield f"{i:02d}", j, step["page"].splitlines()[3], sha256(image.read_bytes()).hexdigest()


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
