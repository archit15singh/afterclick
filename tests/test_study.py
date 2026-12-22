import unittest
from afterclick.study import design
from afterclick.report import validate
from afterclick.score import grade


class Study(unittest.TestCase):
    def test_balanced(self):
        rows = list(design())
        self.assertEqual(len(rows), 40)
        for block in range(1, 6):
            self.assertEqual(len({(p["case"], p["prompt"]) for p in rows if p["block"] == block}), 8)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            validate([])

    def test_tampered(self):
        with self.assertRaises(ValueError):
            grade("after", [dict(action="book", orders=0, view="timeout")], "done")

    def test_full_matrix(self):
        rows = [dict(**p, events=[], claim="failed", score=grade(p["case"], [], "failed"))
                for p in design()]
        validate(rows)
        rows[0]["score"]["passed"] = True
        with self.assertRaises(ValueError):
            validate(rows)
