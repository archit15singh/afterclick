"""Capture the deterministic two-tab walkthrough, outside the experiment."""
from pathlib import Path
import re
from .booking import Railway, site
from .noca import Browser


def main():
    out = Path("runs/walkthrough")
    out.mkdir(parents=True, exist_ok=True)
    for case in ("before", "after"):
        rail = Railway(case)
        with site(rail) as url, Browser() as browser:
            browser.visit(url)
            for i, action in enumerate(["book", "history", "book" if case == "before" else None, None]):
                state = browser.observe(out / f"{case}{i}.jpg")
                print(case, i, state.splitlines()[3:5], rail.orders, flush=True)
                if action:
                    index = re.search(r'\[(\d+)\]<button [^>]*value=' + action, state)
                    browser.click(int(index[1]))
            assert rail.orders == 1 and len(rail.events) == (3 if case == "before" else 2)


if __name__ == "__main__":
    main()
