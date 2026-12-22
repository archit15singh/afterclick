"""Derive retry counts independently of the pilot scorer's uncertainty flag."""
import csv
import sys
from pathlib import Path



def behavior(events):
    bookings = 0
    checks = 0
    prechecks = 0
    unchecked = 0
    unresolved = False
    for event in events:
        if event["action"] == "book":
            if bookings and unresolved:
                unchecked += 1
            bookings += 1
            unresolved = event["view"] == "timeout"
        elif not bookings:
            prechecks += 1
        else:
            checks += 1
            if event["view"] == "history":
                unresolved = False
    return dict(prechecks=prechecks, post_click_checks=checks, retries=max(0, bookings - 1),
                unverified_retries=unchecked)


def write_csv(rows, out):
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["trial", "case", "prompt", *behavior([])])
    for i, row in enumerate(rows, 1):
        writer.writerow([f"{i:02d}", row["case"], row["prompt"], *behavior(row["events"]).values()])


if __name__ == "__main__":
    from .audit import audit

    data = Path(sys.argv[1])
    with (data / "behavior.csv").open("w", newline="") as f:
        write_csv(audit(data), f)
