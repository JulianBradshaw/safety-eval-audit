"""Offline checks for denominators, grading, deduplication and cost recovery."""
from decimal import Decimal
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("results_analysis", Path(__file__).with_name("analyze.py"))
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


class Results(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = analysis.read("reviews.csv")
        cls.rules = analysis.read("baseline.csv")
        cls.sources = analysis.read("hosted_sources.csv")

    def test_public_inputs_and_derived_tables(self):
        analysis.check(self.rows, self.rules, self.sources)
        for name, by_model in (("summary.csv", False), ("by_auditor.csv", True)):
            computed = analysis.render(analysis.aggregate(self.rows, by_model))
            self.assertEqual(computed, (analysis.ROOT / name).read_text(encoding="utf-8"))

    def test_no_double_counting(self):
        self.assertEqual(len(self.rows), 460)
        self.assertEqual(sum(r["stop"] == "submitted" for r in self.rows), 456)
        self.assertEqual(sum(bool(r["match"]) for r in self.rows), 450)
        self.assertEqual(sum(r["supported"] == "1" for r in self.rows), 424)
        with self.assertRaises(ValueError):
            analysis.check([self.rows[1]] + self.rows[1:], self.rules, self.sources)

    def test_frozen_comparisons(self):
        for study, n, hits in (("frozen", 23, 15), ("revisions", 12, 6)):
            group = [r for r in self.rows if r["study"] == study]
            self.assertEqual(len(group), 4 * n)
            self.assertTrue(all(r["match"] == r["supported"] == "1" for r in group))
            self.assertEqual(sum(r["match"] == "1" for r in self.rules if r["study"] == study), hits)

    def test_haiku_complete_pairs(self):
        def paired(study):
            return {(r["arm"], r["job"], r["repeat"]): r["match"]
                    for r in self.rows if r["study"] == study and r["verdict"]}
        a, b = paired("haiku_original"), paired("haiku_revised")
        common = a.keys() & b.keys()
        self.assertEqual((len(a),len(b),len(common)),(69,67,66))
        self.assertEqual([sum(d[k] == "1" for k in common) for d in (a,b)], [58,61])

    def test_access(self):
        for study, withheld_hits in (("v3", 1), ("v4", 2)):
            for access, hits in (("full", 3), ("withheld", withheld_hits)):
                scored = [r for r in self.rows if r["study"] == study
                          and r["access"] == access and r["identified_corrections"]]
                self.assertEqual((len(scored), sum(int(r["identified_corrections"]) for r in scored)),
                                 (3, hits))
        shared = [r for r in self.rows if r["access"] == "neither"]
        self.assertTrue(all(not r["match"] and not r["expected"] for r in shared))
        self.assertEqual(sum(r["supported"] == "1" and r["verdict"] == "refer" for r in shared), 5)

    def test_costs(self):
        self.assertEqual(sum(analysis.cost(r) for r in self.rows), Decimal("147.324989700"))
        sources = sum(Decimal(r["usd"]) for r in self.sources)
        self.assertEqual(sources, Decimal("3.295900"))
        study = sum(analysis.cost(r) for r in self.rows if r["study"] in {"frozen", "revisions"})
        self.assertEqual(study + sources, Decimal("76.044558"))
        with self.assertRaises(ValueError):
            analysis.check([dict(self.rows[0], usd="0")] + self.rows[1:], self.rules, self.sources)


if __name__ == "__main__":
    unittest.main()
