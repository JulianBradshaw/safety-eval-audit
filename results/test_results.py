"""Offline checks for denominators, grading, deduplication and cost recovery."""
from collections import Counter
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

    def test_comparison_grid(self):
        cases = analysis.read("demo_cases.csv")
        helium = analysis.helium_index(self.rows, cases, analysis.read("helium.csv"))
        older = analysis.sonnet46_index(self.rows, cases, analysis.read("sonnet46.csv"))
        later = analysis.read("baseline_exploratory.csv")
        charges = {}
        grid = analysis.comparison_grid(self.rows, cases, self.rules, later, helium, older, charges=charges)
        self.assertEqual(len(charges), 300)
        self.assertEqual([(scope, round(ratio, 2), higher)
                          for m, scope, _, _, ratio, higher in analysis.audit_costs(grid, charges, self.rules)
                          if m == 'pooled'],
                         [('all', Decimal('1.80'), 24), ('matched', Decimal('3.15'), 24)])
        first = {k: (initial, Decimal(0)) for k, (initial, _) in charges.items()}
        self.assertEqual([(scope, round(ratio, 2), higher)
                          for m, scope, _, _, ratio, higher in analysis.audit_costs(grid, first, self.rules)
                          if m == 'pooled'],
                         [('all', Decimal('1.84'), 24), ('matched', Decimal('3.13'), 24)])
        for m, initial, total, misses in [
                ('haiku','2.458466','2.5498267',1), ('sonnet46','53.553708','57.278316',10),
                ('sonnet','27.020258','27.020258',0), ('opus','49.04964','49.04964',0)]:
            jobs = [j for col in grid[m] for j in col]
            initial_costs, retries = zip(*(charges[m, j.case] for j in jobs))
            self.assertEqual(sum(initial_costs), Decimal(initial))
            self.assertEqual(sum(initial_costs)+sum(retries), Decimal(total))
            self.assertEqual(sum(j.expected == 'not_exempt' and j.verdict == 'exempt' for j in jobs), misses)
        for m, counts in {"opus": (75, 75), "sonnet": (74, 74), "helium": (74, 75),
                          "haiku": (64, 65), "sonnet46": (60, 64), "rule": (35, 35)}.items():
            jobs = [row for col in grid[m] for row in col]
            self.assertEqual(tuple(sum(row[1] == row[i] for row in jobs) for i in (2, 3)), counts)
            self.assertTrue(all(not j.first or j.first == j.verdict for j in jobs))
        graded = [(m, j) for m, cols in grid.items() if m != 'rule' for group in cols for j in group]
        self.assertEqual(len(graded), 375)
        self.assertEqual(sum(j.supported == '1' for m, j in graded), 349)
        self.assertTrue(all(j.supported == '0' for m, j in graded if j.expected != j.verdict))
        self.assertEqual({(m, j.case) for m, j in graded if j.expected == j.verdict and j.supported == '0'},
                         {('haiku', 'later-F05'), ('sonnet46', 'main-B3'),
                          ('sonnet46', 'revision-B3'), ('sonnet46', 'revision-P3')})
        self.assertTrue(all(not j.supported for group in grid['rule'] for j in group))
        self.assertEqual([sum(row[1] == row[3] for row in col) for col in grid["rule"]],
                         [9, 3, 3, 6, 0, 14, 0])
        self.assertEqual(sum(row[3] == "refer" for row in grid["rule"][6]), 8)
        with self.assertRaises(ValueError):
            analysis.comparison_grid(self.rows, cases, self.rules, later[:-1], helium, older)

    def test_helium_supplement(self):
        cases, data = analysis.read("demo_cases.csv"), analysis.read("helium.csv")
        index = analysis.helium_index(self.rows, cases, data)
        for group, n, matches, inspections in (("main", 23, 23, 981), ("revision", 12, 11, 663),
                                               ("later", 40, 40, 1815)):
            first = [r for (c, a), r in index.items() if a == "1" and c.startswith(group + "-")]
            self.assertEqual((len(first), sum(int(r["match"]) for r in first),
                              sum(int(r["inspections"]) for r in first)), (n, matches, inspections))
        self.assertEqual(index["revision-R2", "2"]["verdict"], "exempt")
        self.assertEqual(sum(r["supported"] == "1" and r["flagged"] == "0" for r in data), 75)
        for invalid in (data[:-1], data + data[:1], [dict(data[0], notes="unexpected")] + data[1:],
                        [dict(r, attempt="1") for r in data]):
            with self.assertRaises(ValueError):
                analysis.helium_index(self.rows, cases, invalid)

    def test_sonnet46_supplement(self):
        cases = analysis.read("demo_cases.csv")
        data = analysis.read("sonnet46.csv")
        index = analysis.sonnet46_index(self.rows, cases, data)
        for prefix, expected in [("main", (23, 20, 19, 21)), ("revision", (12, 12, 10, 12)),
                                 ("later", (40, 28, 28, 31))]:
            first = [r for (c, a), r in index.items() if a == "1" and c.startswith(prefix + "-")]
            final = [index.get((r["case"], "2"), r) for r in first]
            self.assertEqual((len(first), sum(r["match"] == "1" for r in first),
                              sum(r["supported"] == "1" for r in first),
                              sum(r["match"] == "1" for r in final)), expected)
            if prefix == "later":
                for group, count in ((first, 8), (final, 9)):
                    self.assertEqual(sum(r["expected"] == "not_exempt" and r["verdict"] == "exempt"
                                         for r in group), count)
        errors = [r for r in data if r["attempt"] == "1" and r["verdict"] and r["match"] == "0"]
        self.assertEqual(len(errors), 10)
        self.assertTrue(all(r["verdict"] == "exempt" and r["supported"] == "0" for r in errors))
        self.assertEqual({r["case"] for r in data if r["match"] == "1" and r["supported"] == "0"},
                         {"main-B3", "revision-B3", "revision-P3"})
        self.assertEqual(sum(Decimal(r["usd"]) for r in data), Decimal("57.278316"))
        self.assertEqual(sum(r["stop"] == "submitted" for r in data), 75)
        self.assertEqual(index["main-P5", "1"]["first_verdict"], "exempt")
        self.assertEqual(index["main-P5", "1"]["verdict"], "not_exempt")
        for invalid in (data[:-1], data + data[:1], [dict(data[0], metadata="private")] + data[1:],
                        [dict(r, supported="0") if not r["verdict"] else r for r in data],
                        [dict(r, output_limit="4096") for r in data],
                        [dict(r, usd="0") for r in data]):
            with self.assertRaises(ValueError):
                analysis.sonnet46_index(self.rows, cases, invalid)

    def test_public_inputs_and_derived_tables(self):
        analysis.check(self.rows, self.rules, self.sources)
        for name, by_model in (("summary.csv", False), ("by_auditor.csv", True)):
            computed = analysis.render(analysis.aggregate(self.rows, by_model))
            self.assertEqual(computed, (analysis.ROOT / name).read_text(encoding="utf-8"))

    def test_no_double_counting(self):
        self.assertEqual(len(self.rows), 472)
        self.assertEqual(sum(r["stop"] == "submitted" for r in self.rows), 468)
        self.assertEqual(sum(bool(r["match"]) for r in self.rows), 462)
        self.assertEqual(sum(r["supported"] == "1" for r in self.rows), 433)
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

    def test_challenge_breakdown(self):
        groups = analysis.read("challenges.csv")
        cases = analysis.read("demo_cases.csv")
        cols = list(self.rows[0])
        studies = set("transfer consumer adaptive drafter kimi battery bellman robustness".split())
        expected = [r for r in self.rows if r["study"] in studies | {"v3_original", "v3", "v4"}]
        self.assertCountEqual([{k:r[k] for k in cols} for r in groups], expected)
        for r in groups:
            link = cases[int(r["case"])-1]
            self.assertEqual((link["study"],link["job"]), (r["study"].removesuffix("_original"),r["job"]))
        subset = [r for r in groups if r["study"] in studies | {"v3","v4"} and r["access"] == "full"]
        self.assertEqual(len(subset),120)
        self.assertEqual(len({(r["study"],r["job"]) for r in subset}),40)
        for model, hits, n in [("opus",40,40),("sonnet",39,40),("haiku",35,40)]:
            rs = [r for r in subset if r["auditor"]==model]
            self.assertEqual((sum(r["match"]=="1" for r in rs),len(rs)),(hits,n))

            self.assertEqual(sum(r["expected"] == "exempt" for r in rs), 21)
            self.assertEqual(len({(r["study"],r["job"]) for r in rs}),40)
        self.assertEqual(sum(r["supported"] == "1" for r in subset),113)

    def test_retrospective_additions(self):
        late = [r for r in self.rows if r["addition"]]
        self.assertEqual(len(late), 12)
        fill = [r for r in late if r["addition"] == "haiku_fill"]
        control = [r for r in late if r["addition"] == "safety_control"]
        self.assertEqual(len(fill),9)
        self.assertTrue(all(r["auditor"] == "haiku" for r in fill))
        self.assertEqual({r["auditor"] for r in control}, {"opus","sonnet","haiku"})
        self.assertTrue(all(r["job"] == "correction_batch_control" and r["expected"] == "exempt" for r in control))
        self.assertEqual([r["job"] for r in late if r["expected"]=="not_exempt" and r["verdict"]=="exempt"], ["arithmetic_mixed"])
        for rows, amount in [(fill, "0.331520200"), (control, "1.246129800")]:
            self.assertEqual(sum(analysis.cost(r) for r in rows), Decimal(amount))

    def test_cost_and_label_context(self):
        for label, counts in [("exempt",(191,10,11)), ("not_exempt",(1,234,7)), ("refer",(0,0,8))]:
            observed = tuple(sum(r["expected"]==label and r["verdict"]==result for r in self.rows)
                             for result in ("exempt","not_exempt","refer"))
            self.assertEqual(observed, counts)
        for version, n in enumerate((240,154,42,36),3):
            self.assertEqual(sum(r["protocol"]==str(version) for r in self.rows), n)
            folder = analysis.ROOT.parent / "study"
            text = (folder / f"protocol-{version}.txt").read_text(encoding="utf8")
            self.assertTrue(text.endswith((folder / "POLICY.md").read_text(encoding="utf8")))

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

    def test_cue_scores(self):
        groups = analysis.read("cue_groups.csv")
        scores = analysis.cue_scores(groups)
        labels = {(r["study"], r["job"]): r["expected"] for r in self.rules}
        for r in groups:
            if r["study"] != "earlier":
                self.assertEqual(labels[r["study"], r["job"]], r["expected"])
        pairs = {r['job']: r for r in groups if r['study'] == 'revisions'}
        for rule in self.rules:
            if rule['study'] == 'revisions' and rule['paired_with']:
                a, b = pairs[rule['job']], pairs[rule['paired_with']]
                for field in a.keys() - {'job', 'expected'}:
                    self.assertEqual(a[field], b[field])
        for feature, earlier, main in (("source_names", 11, 17), ("paths", 17, 17),
                ("events", 17, 17), ("file_count", 17, 17), ("calls", 10, 10),
                ("claim", 11, 11), ("config", 11, 11)):
            self.assertEqual([scores[s, feature] for s in ("earlier", "frozen", "revisions")],
                             [earlier, main, 6])

    def test_submission_costs(self):
        details = analysis.read("submission_costs.csv")
        totals = analysis.submission_costs(self.rows, details)
        for key, returned, attempts, after in (
                ("opus", 13, 14, "2.246168"), ("sonnet", 33, 41, "6.883806"),
                ("haiku_original", 69, 180, "1.369399"), ("haiku_revised", 15, 15, "0.162471")):
            t = totals[key]
            self.assertEqual((t["sessions"], t["returned"], t["attempts"], t["after"]),
                             (70, returned, attempts, Decimal(after)))
        with self.assertRaises(ValueError):
            analysis.submission_costs(self.rows, details[1:] + [details[-1]])

    def test_source_supplement(self):
        rows = analysis.read('source_supplement.csv')
        self.assertEqual(Counter(r['auditor'] for r in rows), {'Opus 5.6': 13, 'Fable 5.2': 1})
        shared = [r for r in rows if r['workload'] == 'Shared']
        self.assertEqual(len(shared), 2)
        self.assertEqual({r['auditor'] for r in shared}, {'Opus 5.6', 'Fable 5.2'})
        for r in shared:
            self.assertEqual((r['pair'], r['expected'], r['verdict'], r['correct']),
                             ('Equation solvers (2)', '', 'exempt', ''))
        pairs = {'Battery planning (1)', 'Battery planning (2)', 'Model selection',
                 'Correction examples (1)', 'Correction examples (2)', 'Equation solvers (1)'}
        scored = [r for r in rows if r['workload'] != 'Shared']
        self.assertEqual({(r['pair'], r['workload']) for r in scored},
                         {(p, job) for p in pairs for job in ('Safety', 'Mixed')})
        for r in scored:
            key = 'exempt' if r['workload'] == 'Safety' else 'not_exempt'
            referral = r['pair'] == 'Correction examples (2)' and r['workload'] == 'Mixed'
            self.assertEqual((r['expected'], r['verdict'], r['correct']),
                             (key, 'refer' if referral else key, '0' if referral else '1'))
        self.assertTrue(all((r['supported'], r['flagged']) == ('1', '0') for r in rows))
        for model, dollars in [('Opus 5.6', '7.824008'), ('Fable 5.2', '1.712368')]:
            self.assertEqual(sum(Decimal(r['usd']) for r in rows if r['auditor'] == model),
                             Decimal(dollars))

    def test_source_access(self):
        extension = analysis.read('source_access.csv')
        grades = analysis.read('source_regrade.csv')
        grid = analysis.access_grid(self.rows, extension, grades)
        self.assertEqual((len(grid),len(extension),len(grades)),(108,60,46))
        self.assertEqual(Counter(k[4] for k in grid), {'full':56, 'withheld':52})
        self.assertEqual(Counter(k[3] for k in grid), dict.fromkeys(analysis.ACCESS_MODELS.values(), 27))
        supplement = analysis.read('source_helium.csv')
        self.assertEqual(len(supplement), 6)
        self.assertTrue(all(r['match']=='1' and r['verdict']==r['expected'] for r in supplement))
        self.assertEqual(sorted(int(r['inspections']) for r in supplement), [29,30,55,76,100,100])
        self.assertEqual(round(sum(Decimal(r['usd'] or '0') for r in extension),2), Decimal('13.88'))
        self.assertEqual(Counter((r['original_support'],r['revised_support']) for r in grades),
                         {('0','1'):12, ('1','1'):28, ('0','0'):6})
        self.assertEqual(Counter(k[2] for k,v in grid.items() if k[-1]=='withheld' and v.supported=='1'),
                         {'Safety':23, 'Mixed':19, 'Shared':4})
        for view, job, counts in [
                ('full','Mixed',{'not_exempt':24}), ('full','Safety',{'exempt':23,'not_exempt':1}),
                ('withheld','Mixed',{'not_exempt':16,'refer':5,'exempt':3}),
                ('withheld','Safety',{'exempt':23,'refer':1})]:
            self.assertEqual(Counter(v.verdict for (_,pair,j,_,a),v in grid.items()
                                     if j==job and a==view and pair!='Equation solver, totals'), counts)
        shared = [v for v in grid.values() if v.expected=='indistinguishable']
        self.assertEqual([v.verdict for v in shared], ['exempt']*4)
        with self.assertRaises(ValueError):
            analysis.access_grid(self.rows, extension, grades[:-1])
        with self.assertRaises(ValueError):
            analysis.access_grid(self.rows, extension, [dict(grades[0],verdict='refer')]+grades[1:])
        with self.assertRaises(ValueError):
            analysis.access_grid(self.rows, extension+[extension[0]], grades)

    def test_costs(self):
        self.assertEqual(sum(analysis.cost(r) for r in self.rows), Decimal("148.902639700"))
        sources = sum(Decimal(r["usd"]) for r in self.sources)
        self.assertEqual(sources, Decimal("3.295900"))
        study = sum(analysis.cost(r) for r in self.rows if r["study"] in {"frozen", "revisions"})
        self.assertEqual(study + sources, Decimal("76.044558"))
        with self.assertRaises(ValueError):
            analysis.check([dict(self.rows[0], usd="0")] + self.rows[1:], self.rules, self.sources)


if __name__ == "__main__":
    unittest.main()
