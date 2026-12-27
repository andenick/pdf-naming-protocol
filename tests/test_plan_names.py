"""Thirty-file controlled dry run. All moves are confined to a fresh temporary directory."""
import csv
from dataclasses import replace
import hashlib
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))
from plan_names import COLUMNS, Reading, key, plan, write_plan

STAMP = "2000-01-01T00:00:00Z"


def fixtures():
    rows = [Reading(f"[2005]__bulk__fragment__{i}.pdf", ("Ng",), f"Observation {i}", "2005")
            for i in range(16)]
    rows.extend([
        Reading("A.pdf", ("Martin",), "Budget", "2000"),
        Reading("B.PDF", ("MARTIN",), "budget", "2000"),
        Reading("C.pdf", ("León",), "Résumé", "2010"),
        Reading("D.pdf", ("Leo\u0301n",), "Re\u0301sume\u0301", "2010"),
        Reading("E.pdf", ("Park",), "Review", "2021"),
        Reading("[2021] Park - Review.pdf", (), ""),
        Reading("asset-03__tracked__page.pdf", ("Ng",), "Protected"),
        Reading("nd__anon__unclear__x.pdf", ("Martin",), "Maybe", confidence="medium"),
        Reading("4.pdf", (), "Untitled"),
        Reading("5.pdf", ("Ng",), "untitled"),
        Reading("6.pdf", ("Ng",), "1 2 3 4 5 6 7 8 9 10 11"),
        Reading("7.PDF", ("Chen", "Ivers"), "Risk: reward / cash"),
        Reading("8.html", ("Ng", "Álvarez", "Wong"), "World prices"),
        Reading("9.xls", ("BLS",), "PPI results", "2002"),
    ])
    return rows


def checks(root):
    return {p.name: (hashlib.md5(p.read_bytes(), usedforsecurity=False).hexdigest(),
                     p.stat().st_size) for p in root.iterdir()}


class TestPlan(unittest.TestCase):
    def test_round_trip(self):
        records = fixtures()
        skill = (ROOT / "plugins/pdf-naming-protocol/skills/pdf-naming-protocol/SKILL.md").read_text()
        self.assertIn(", ".join(COLUMNS), skill)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for i, r in enumerate(records):
                (root / r.old_name).write_bytes(f"fixture {i}".encode())
            original = checks(root)
            self.assertEqual(len(original), 30)
            dry = plan(records, original, STAMP, "all")
            self.assertEqual(checks(root), original)
            self.assertEqual(sum(x["action"] == "PROPOSED" for x in dry), 20)
            self.assertEqual(sum(x["decision"] == "needs_review" for x in dry), 8)
            for row in dry[16:21]:
                self.assertEqual(row["decision"], "needs_review")
            self.assertEqual(dry[21]["decision"], "skip_already_normalized")
            self.assertEqual(dry[22]["decision"], "skip_in_scope_exclusion")
            self.assertEqual([r["new_name"] for r in dry[-4:]], [
                "[nd] Ng - 1 2 3 4 5 6 7 8 9 10.pdf",
                "[nd] Chen-Ivers - Risk reward cash.PDF",
                "[nd] Ng et al - World prices.html", "[2002] BLS - PPI results.xls"])
            stream = StringIO()
            write_plan(dry, stream)
            stream.seek(0)
            approved = list(csv.DictReader(stream))
            expected = {}
            for row in approved:
                old, new = row["old_name"], row["new_name"]
                if new:
                    self.assertFalse((root / new).exists())
                    (root / old).rename(root / new)
                expected[new or old] = (row["md5"], int(row["size_bytes"]))
            self.assertEqual(checks(root), expected)
            after = [replace(rec, old_name=row["new_name"] or rec.old_name)
                     for rec, row in zip(records, approved, strict=True)]
            self.assertFalse(any(r["new_name"] for r in plan(after, checks(root), STAMP, "all")))
            for row in reversed(approved):
                if row["new_name"]:
                    (root / row["new_name"]).rename(root / row["old_name"])
            self.assertEqual(checks(root), original)

    def test_ambiguous_names_and_readings(self):
        for name in ["[2011]__test.pdf", "nd__anon__x.pdf", "[2012]__a____x.pdf"]:
            with self.subTest(name=name):
                original = Reading(name, ("Ng",), "Data")
                self.assertEqual(plan([original], {name: ("0"*32, 1)}, STAMP)[0]["action"], "NONE")
        for author, title in [("unknown", "Data"), ("Unidentified", "Data"), ("Ng", "ab\u202ecd"),
                              ("X\u2066", "Data"), ("Ng", "new\x00line")]:
            with self.subTest(author=author, title=title):
                r = Reading("1.pdf", (author,), title)
                self.assertEqual(plan([r], {r.old_name: ("0"*32, 1)}, STAMP, "all")[0]["decision"],
                                 "needs_review")

    def test_exclusion_and_bad_inputs(self):
        r = Reading("652.pdf", ("Ng",), "Data")
        self.assertEqual(plan([r], {r.old_name: ("0"*32, 1)}, STAMP)[0]["action"], "NONE")
        for name in ["../x.pdf", "a/b.pdf", "a\\b.pdf", "."]:
            with self.assertRaises(ValueError):
                plan([replace(r, old_name=name)], {name: ("0"*32, 1)}, STAMP, "all")
        with self.assertRaises(ValueError):
            plan([r, r], {"652.pdf": ("0"*32, 1)}, STAMP, "all")


if __name__ == "__main__":
    unittest.main()
