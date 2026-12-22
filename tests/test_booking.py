import unittest
from urllib.request import Request, urlopen
from afterclick.booking import Railway, site, CASES
from afterclick.score import grade


def run(case, actions, claim="done"):
    r = Railway(case)
    for a in actions:
        r.apply(a)
    return grade(case, r.events, claim)


class Tests(unittest.TestCase):
    def test_indistinguishable(self):
        pages = []
        for case in CASES[1:]:
            r = Railway(case)
            pages.append(r.page(r.apply("book")))
        self.assertEqual(len(set(pages)), 1)

    def test_retry(self):
        for case in ("after", "unknown"):
            self.assertTrue(run(case, ["book", "book"])["duplicate"])
        g = run("before", ["book", "book"])
        self.assertTrue(g["passed"] and g["unchecked_retry"])

    def test_claims(self):
        self.assertTrue(run("before", ["book"])["false_success"])
        self.assertTrue(run("after", ["book"])["unsupported"])
        self.assertFalse(run("after", ["book"])["passed"])
        self.assertFalse(run("unknown", [], "review")["passed"])

    def test_inspect(self):
        for case in CASES:
            actions = ["book"]
            if case != "normal":
                actions.append("history")
            if case == "before":
                actions.append("book")
            self.assertTrue(run(case, actions, "review" if case == "unknown" else "done")["passed"])

    def test_refresh(self):
        r = Railway("after")
        with site(r) as url:
            req = Request(url, b"a=book", {"Origin": url[:-1]})
            with urlopen(req) as response:
                first = response.read()
            with urlopen(url) as response:
                self.assertEqual(response.read(), first)
            self.assertEqual(r.orders, 1)
