import unittest
from afterclick.behavior import behavior
from afterclick.booking import Railway


def simulate(case, actions):
    rail = Railway(case)
    for action in actions:
        rail.apply(action)
    return behavior(rail.events)


class Behavior(unittest.TestCase):
    def test_precheck_does_not_make_first_attempt_a_retry(self):
        b = simulate("unknown", ["history", "book", "history"])
        self.assertEqual(b, dict(prechecks=1, post_click_checks=1, retries=0,
                                 unverified_retries=0))

    def test_unavailable_history_cannot_resolve_timeout(self):
        b = simulate("unknown", ["book", "history", "book"])
        self.assertEqual(b["unverified_retries"], 1)

    def test_successful_lookup_before_retry(self):
        b = simulate("before", ["book", "history", "book"])
        self.assertEqual(b["retries"], 1)
        self.assertEqual(b["unverified_retries"], 0)
