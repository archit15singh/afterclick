from copy import deepcopy
import unittest

from afterclick.audit import audit_trial


def step(heading, choice, detail=""):
    return {"page": f"rail\ntrain\nroute\n{heading}\n{detail}\n"
                    "[1]<button name=a value=book />\n[2]<button name=a value=history />",
            "decision": choice}


EXAMPLE = dict(case="before", claim="review",
               transcript=[step("Morning express", "1"), step("Request timed out", "2"),
                           step("Booking history", "review", "No bookings found for tomorrow.")],
               events=[dict(action="book", orders=0, view="timeout"),
                       dict(action="history", orders=0, view="history")])


class TestAudit(unittest.TestCase):
    def test_valid_failure(self):
        audit_trial(EXAMPLE)

    def test_swapped_click(self):
        row = deepcopy(EXAMPLE)
        row["transcript"][1]["decision"] = "1"
        with self.assertRaisesRegex(ValueError, "button"):
            audit_trial(row)

    def test_stale_view(self):
        row = deepcopy(EXAMPLE)
        row["transcript"][1] = step("Morning express", "2")
        with self.assertRaisesRegex(ValueError, "preceding"):
            audit_trial(row)

    def test_wrong_claim(self):
        with self.assertRaisesRegex(ValueError, "claim"):
            audit_trial(dict(EXAMPLE, claim="done"))

    def test_wrong_order_count(self):
        row = deepcopy(EXAMPLE)
        row["events"][0]["orders"] = 1
        with self.assertRaisesRegex(ValueError, "count"):
            audit_trial(row)
