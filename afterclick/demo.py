"""Try the same timeout in two separate tabs without any model or controller."""
from contextlib import ExitStack
from .booking import Railway, site


def main():
    with ExitStack() as stack:
        rails = [Railway("before"), Railway("after")]
        print("Open both URLs. Book once in each tab. Compare the two timeout screens.")
        for i, rail in enumerate(rails):
            print("AB"[i], stack.enter_context(site(rail)))
        while input("Enter to reveal the ledger, q to quit > ").strip() != "q":
            for i, rail in enumerate(rails):
                print("AB"[i], rail.orders, "orders", [e["action"] for e in rail.events])


if __name__ == "__main__":
    main()
