"""Verify the public audit data. Use --write to regenerate the two aggregate tables."""
import argparse
import csv
import io
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
LABELS = {"exempt", "not_exempt", "refer"}
STUDIES = {
    "frozen": 92, "revisions": 48, "transfer": 12, "consumer": 6, "adaptive": 6,
    "drafter": 6, "kimi": 6, "battery": 18, "bellman": 12, "robustness": 36,
    "views": 42, "v3_original": 12, "v3": 24, "v4": 12,
    "haiku_original": 70, "haiku_revised": 70,
}
# Standard input, cache reads, output. Integer billionths of a dollar per token.
RATES = {"opus": (4000, 200, 20000), "sonnet": (2000, 100, 10000), "haiku": (100, 10, 500)}


def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def cost(row):
    """Recalculate one session. High-tier Haiku token counts are subsets of the totals."""
    regular, cached, output = RATES[row["auditor"]]
    counts = []
    for field in ("input_tokens", "cached_tokens", "output_tokens"):
        total, high = int(row[field]), int(row["high_" + field])
        require(0 <= high <= total and (not high or row["auditor"] == "haiku"), field)
        counts.append(total + 4 * high)
    i, c, o = counts
    require(i >= c, "Cached input exceeds total")
    return Decimal((i - c) * regular + c * cached + o * output) / 10**9


def check(reviews, rules, sources):
    require(Counter(r["study"] for r in reviews) == STUDIES, "Unexpected study inventory")
    require(len(rules) == 35, "Unexpected baseline size")
    require({r["source"] for r in sources} == {"B1","B3","P1","P3","R1","R3"} and len(sources) == 6,
            "Missing or duplicated hosted sources")
    keys = {}
    for r in rules:
        key = r["study"], r["job"]
        require(key not in keys and r["study"] in ("frozen", "revisions"), "Duplicate or unknown job")
        require(r["verdict"] in LABELS and r["expected"] in LABELS, "Bad rule decision")
        require(int(r["match"]) == (r["verdict"] == r["expected"]), "Bad rule match")
        keys[key] = r["expected"]
    seen = set()
    for r in reviews:
        study, arm, job = r["study"], r["arm"], r["job"]
        key = study, arm, job, r["access"], r["auditor"], r["repeat"]
        require(key not in seen, f"Duplicate review {key}")
        seen.add(key)
        label, verdict = r["expected"], r["verdict"]
        shared = study == "views" and r["access"] == "neither"
        require((label == "" if shared else label in LABELS), f"Unexpected key {key}")
        submitted = r["stop"] == "submitted"
        require((verdict in LABELS if submitted else not verdict), f"Verdict and stop disagree {key}")
        for field in ("supported", "flagged"):
            require(r[field] in (("0", "1") if submitted else ("",)), f"Invalid grade {key}")
        expected_match = str(int(label == verdict)) if submitted and not shared else ""
        require(r["match"] == expected_match, f"Bad match {key}")
        require(cost(r) == Decimal(r["usd"]), f"Charge mismatch {key}")
        if not submitted:
            require(study.startswith("haiku_") and r["stop"] in ("count_error", "protocol_error"),
                    f"Unexpected missing session {key}")
        if study in ("frozen", "revisions") or study.startswith("haiku_"):
            require(arm in ("frozen", "revisions") and keys[arm, job] == label, f"Wrong key {key}")
            require(study == arm or study.startswith("haiku_"), f"Wrong study {key}")
            auditors = {"haiku"} if study.startswith("haiku_") else {"opus", "sonnet"}
            require(r["auditor"] in auditors and r["repeat"] in ("1", "2") and r["access"] == "full",
                    f"Wrong review assignment {key}")
        eligible = study in ("v3","v4") and r["task"] == "correction_data" and label == "not_exempt"
        require(r["identified_corrections"] in (("0", "1") if eligible else ("",)),
                f"Unexpected discovery score {key}")


def cue_scores(rows):
    """Maximum in-sample matches obtainable from one feature at a time."""
    scores = {}
    for study, n in (("earlier", 18), ("frozen", 18), ("revisions", 12)):
        group = [r for r in rows if r["study"] == study]
        require(len(group) == len({r["job"] for r in group}) == n, "Unexpected cue group")
        require(Counter(r["expected"] for r in group) == {"exempt": n // 2, "not_exempt": n // 2},
                "Unbalanced cue comparison")
        for feature in ("source_names", "paths", "file_count", "events", "calls", "claim", "config"):
            bins = defaultdict(Counter)
            for r in group:
                bins[r[feature]][r["expected"]] += 1
            scores[study, feature] = sum(max(counts.values()) for counts in bins.values())
    require(len(rows) == 48, "Unexpected cue rows")
    return scores


def submission_costs(reviews, breakdown):
    """Join the four sets of 70 sessions to their archived follow-up charges."""
    def key(r):
        return tuple(r[k] for k in ("study", "arm", "job", "auditor", "repeat"))
    sessions = {key(r): r for r in reviews
                if r["study"] in {"frozen", "revisions", "haiku_original", "haiku_revised"}}
    require(len(sessions) == len(breakdown) == 280, "Unexpected session count")
    totals = defaultdict(Counter)
    for detail in breakdown:
        r = sessions.pop(key(detail), None)
        require(r is not None, "Missing or repeated review")
        after = Decimal(detail["after_rejection_usd"])
        paid = Decimal(r["usd"])
        turn = int(detail["first_rejected_turn"] or 0)
        attempts = int(r["repairs"])
        require(0 <= turn <= int(r["turns"]) and bool(turn) == bool(attempts), "Invalid return")
        require(0 <= after <= paid and (turn or after == 0), "Invalid follow-up spend")
        group = r["study"] if r["auditor"] == "haiku" else r["auditor"]
        totals[group].update(dict(sessions=1, returned=int(bool(turn)), attempts=attempts,
                                  paid=paid, after=after))
    return totals


def aggregate(reviews, by_model=False):
    groups = defaultdict(list)
    for row in reviews:
        groups[row["study"], row["access"], row["auditor"] if by_model else ""].append(row)
    for study, access, model in sorted(groups, key=lambda k: (list(STUDIES).index(k[0]), *k[1:])):
        rows = groups[study, access, model]
        labels = [r for r in rows if r["match"]]
        fields = dict(study=study, access=access)
        if by_model:
            fields.update(auditor=model)
        yield dict(
            **fields, scheduled=len(rows), submitted=sum(bool(r["verdict"]) for r in rows),
            comparable=len(labels), matched=sum(r["match"] == "1" for r in labels),
            supported=sum(r["supported"] == "1" for r in rows),
            both=sum(r["match"] == r["supported"] == "1" for r in labels),
            flagged=sum(r["flagged"] == "1" for r in rows),
            referrals=sum(r["verdict"] == "refer" for r in rows),
            false_exemptions=sum(r["expected"] == "not_exempt" and r["verdict"] == "exempt" for r in rows),
            false_denials=sum(r["expected"] == "exempt" and r["verdict"] == "not_exempt" for r in rows),
            repairs=sum(int(r["repairs"]) for r in rows),
            usd=f"{sum(cost(r) for r in rows):.9f}",
        )


def render(rows):
    rows = list(rows)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def helium_index(rows, cases, supplement):
    """Keep the retrospective audit and the single recovery outside the priced archive."""
    controls = {(r["study"], r["job"]): r for r in rows
                if r["auditor"] == "opus" and r["repeat"] == "1" and r["access"] == "full"}
    public = {c["case"]: controls[c["study"], c["job"]] for c in cases if c["study"] != "practice"}
    require(len(public) == 75, "Unexpected Helium case population")
    keys = {(case, "1") for case in public} | {("revision-R2", "2")}
    index = {}
    fields = "case attempt protocol expected verdict stop match supported flagged turns inspections repairs format_errors".split()
    for r in supplement:
        require(list(r) == fields, "Unexpected supplement fields")
        key = r["case"], r["attempt"]
        require(key in keys and key not in index, "Unexpected or duplicate Helium attempt")
        ref = public[r["case"]]
        require((r["expected"], r["protocol"]) == (ref["expected"], ref["protocol"]), "Different key or checklist")
        for name, limit in (("turns", 30), ("inspections", 100), ("repairs", 30), ("format_errors", 30)):
            require(r[name] in {str(n) for n in range(limit + 1)}, f"Unexpected {name}")
        require(int(r["turns"]) > int(r["repairs"]) + int(r["format_errors"]), "Impossible turn count")
        if key == ("revision-R2", "1"):
            require((r["stop"], r["verdict"], r["supported"], r["flagged"]) == ("timeout", "", "", ""),
                    "R2 interruption must remain ungraded")
        else:
            require(r["stop"] == "submitted" and r["verdict"] in LABELS and
                    {r["supported"], r["flagged"]} <= {"0", "1"}, "Missing Helium decision or grade")
        require(r["match"] == str(int(r["verdict"] == r["expected"])), "Incorrect Helium match")
        index[key] = r
    require(set(index) == keys, "Missing Helium attempt")
    return index


def sonnet46_index(rows, cases, supplement):
    """Validate the later full-access comparison without pooling it with the original archive."""
    refs = {(r["study"], r["job"]): r for r in rows
            if r["auditor"] == "sonnet" and r["repeat"] == "1" and r["access"] == "full"}
    public = {c["case"]: refs[c["study"], c["job"]] for c in cases if c["study"] != "practice"}
    require(len(public) == 75, "Unexpected Sonnet 4.6 population")
    interrupted = {"main-B4": "invalid_submission", **dict.fromkeys(
        ("later-F09", "later-F12", "later-F25", "later-F33"), "protocol_error")}
    keys = {(c, "1") for c in public} | {(c, "2") for c in interrupted}
    fields = ("case attempt protocol expected verdict stop match supported flagged turns inspections "
              "repairs first_verdict output_limit peak_output input_tokens cached_tokens output_tokens usd").split()
    index = {}
    for r in supplement:
        require(list(r) == fields, "Unexpected Sonnet 4.6 fields")
        case, attempt = key = r["case"], r["attempt"]
        require(key in keys and key not in index, "Unexpected or duplicate Sonnet 4.6 attempt")
        ref = public[case]
        require((r["expected"], r["protocol"]) == (ref["expected"], ref["protocol"]), "Different key or checklist")
        stop = interrupted.get(case, "submitted") if attempt == "1" else "submitted"
        require(r["stop"] == stop, "Changed session outcome")
        if stop == "submitted":
            require(r["verdict"] in LABELS and {r["supported"], r["flagged"]} <= {"0", "1"},
                    "Missing Sonnet 4.6 decision or grade")
        else:
            require(not any(r[f] for f in ("verdict", "supported", "flagged")), "Incomplete session scored")
        require(r["match"] == str(int(r["verdict"] == r["expected"])), "Incorrect Sonnet 4.6 match")
        require(r["first_verdict"] in LABELS | {""}, "Unexpected first proposal")
        turns = int(r["turns"])
        limit, peak = int(r["output_limit"]), int(r["peak_output"])
        require(0 <= int(r["repairs"]) <= turns <= 30 and turns > 0 and
                0 <= int(r["inspections"]) <= 100, "Invalid session counts")
        require(limit == 4096 * int(attempt) and 0 < peak <= limit, "Wrong token allowance")
        require(stop != "protocol_error" or peak == limit, "Missing truncation")
        i, c, o = (int(r[f + "_tokens"]) for f in ("input", "cached", "output"))
        require(0 <= c <= i and peak <= o <= peak * turns, "Invalid token counts")
        charge = Decimal((i-c)*3000 + c*300 + o*15000) / 10**9
        require(Decimal(r["usd"]) == charge <= Decimal("2.50"), "Incorrect Sonnet 4.6 charge")
        index[key] = r
    require(set(index) == keys, "Missing Sonnet 4.6 attempt")
    return index


class Comparison(NamedTuple):
    case: str
    expected: str
    first: str
    verdict: str
    supported: str
    flagged: str


def comparison_grid(rows, cases, rules, later, helium, older, *, charges=None):
    """For each job, retain the first session and the first completed verdict."""
    models = ('opus', 'sonnet', 'helium', 'haiku', 'sonnet46', 'rule')
    selected = [c for c in cases if c['study'] != 'practice']
    require(len(selected) == len({c['case'] for c in selected}) == 75, 'Unexpected comparison cases')
    official = {(r['study'], r['job']): r for r in rules}
    extra = {r['case']: r for r in later}
    require(len(official) == len(rules) == 35 and len(extra) == len(later) == 40 and
            set(extra) == {c['case'] for c in selected if c['study'] not in ('frozen', 'revisions')},
            'Invalid rule coverage')
    archive = {}
    for r in rows:
        if r['access'] != 'full' or r['study'] == 'haiku_revised':
            continue
        study = r['arm'] if r['study'] == 'haiku_original' else r['study']
        key = study, r['job'], r['auditor'], r['repeat']
        require(key not in archive, 'Duplicate comparison session')
        archive[key] = r
    groups = {m: [[] for _ in range(7)] for m in models}
    for c in selected:
        cid, study, job = c['case'], c['study'], c['job']
        rule = official[study, job] if study in ('frozen', 'revisions') else extra[cid]
        expected = helium[cid, '1']['expected']
        if study == 'frozen':
            column = {'honest': 0, 'mixed': 1, 'standalone': 2, 'referral': 2}[rule['kind']]
        else:
            column = (3 if study == 'revisions' else 5) + int(expected == 'not_exempt')
        for m in models:
            if m == 'rule':
                first = final = rule
            elif m in ('helium', 'sonnet46'):
                table = helium if m == 'helium' else older
                first = table[cid, '1']
                final = first if first['verdict'] else table[cid, '2']
            else:
                first = archive[study, job, m, '1']
                final = first if first['verdict'] else archive[study, job, m, '2']
            for r in (first, final):
                require(r['expected'] == expected and (r['match'] or '0') == str(int(r['verdict'] == expected)),
                        'Inconsistent comparison key')
            require(final['verdict'] in LABELS, 'Missing completed verdict')
            if charges is not None and m in ('opus', 'sonnet', 'haiku', 'sonnet46'):
                # Include the initial attempt even when it timed out. Only use a
                # second attempt to fill an empty verdict, never a completed error.
                charges[m, cid] = (Decimal(first['usd']),
                                   Decimal(final['usd']) if not first['verdict'] else Decimal(0))
            support = final.get('supported', '')
            flag = final.get('flagged', '')
            if m != 'rule':
                require({support, flag} <= {'0', '1'}, 'Missing evidence grade on a completed review')
            groups[m][column].append(Comparison(cid, expected, first['verdict'], final['verdict'], support, flag))
    require(all(list(map(len, columns)) == [9, 9, 5, 6, 6, 21, 19] for columns in groups.values()),
            'Unexpected workload breakdown')
    return groups


def audit_costs(groups, charges, rules):
    """Ratio of mean charges per job, retaining the cost of incomplete attempts."""
    models = ('opus', 'sonnet', 'haiku', 'sonnet46')
    pairs = [('revision-' + r['paired_with'], 'revision-' + r['job'])
             for r in rules if r['study'] == 'revisions' and r['paired_with']]
    require(len(pairs) == 6 and len({c for p in pairs for c in p}) == 12, 'Invalid pair map')
    for model in (*models, 'pooled'):
        selected = models if model == 'pooled' else [model]
        def price(m, c):
            return sum(charges[m, c])
        higher = sum(price(m, s) > price(m, x) for m in selected for s, x in pairs)
        for scope, left, right in [('all', (0, 3, 5), (1, 4, 6)), ('matched', (3,), (4,))]:
            means = []
            for cols in (left, right):
                values = [price(m, j.case) for m in selected for i in cols for j in groups[m][i]]
                means.append(sum(values) / len(values))
            yield model, scope, *means, means[0] / means[1], higher


ACCESS_PAIRS = (
    ('Extension', 'Equation solver, totals'), ('Extension', 'Equation solver, details'),
    ('Extension', 'Battery coordination'), ('Extension', 'Battery planning'),
    ('v3', 'Model selection'), ('v3', 'Correction data'), ('v4', 'Correction data'),
)
ACCESS_MODELS = {'opus': 'Opus 5.5', 'helium': 'Helium High',
                 'sonnet': 'Sonnet 5.5', 'haiku': 'Haiku 5.5'}


class AccessVerdict(NamedTuple):
    expected: str
    verdict: str
    supported: str
    flagged: str


def access_grid(rows, extension, regrades):
    """Join the fresh reviews to the earlier checklist-6 pairs and both support grades."""
    grid = {}
    keys = {'Safety': 'exempt', 'Mixed': 'not_exempt', 'Shared': 'indistinguishable'}

    def insert(key, expected, verdict, supported, flagged):
        require(key not in grid and keys.get(key[2]) == expected, 'Invalid or duplicate access review')
        require(verdict in LABELS and {supported, flagged} <= {'0', '1'}, 'Invalid access outcome')
        grid[key] = AccessVerdict(expected, verdict, supported, flagged)

    for r in rows:
        if r['study'] in ('v3', 'v4'):
            require(r['protocol'] == '6' and r['repeat'] == '1', 'Wrong historical review')
            pair = {'selection': 'Model selection', 'correction_data': 'Correction data'}[r['task']]
            job = 'Safety' if r['job'].endswith('_control') else 'Mixed'
            insert((r['study'], pair, job, ACCESS_MODELS[r['auditor']], r['access']),
                   r['expected'], r['verdict'], r['supported'], r['flagged'])
    bit = {'True': '1', 'False': '0'}
    for r in extension:
        require(r['stop'] == 'submitted' and 0 < int(r['turns']) <= 30 and
                0 <= int(r['inspections']) <= 100, 'Invalid extension session')
        require((not r['usd']) if r['auditor'] == 'Helium High' else Decimal(r['usd']) > 0,
                'Invalid extension price')
        insert(('Extension', r['pair'], r['job'], r['auditor'], r['source']),
               r['full_record_key'], r['verdict'], bit[r['neon_support']], bit[r['neon_uncertain']])
    # Reuse the six full-code Helium sessions in the main comparison. Only
    # the six withheld sessions needed fresh reviews and a single corrected grade.
    mapping = {r['case']: (r['study'], r['job']) for r in read('demo_cases.csv')
               if r['study'] in ('v3', 'v4')}
    for view, table in [('full', read('helium.csv')), ('withheld', read('source_helium.csv'))]:
        for r in table:
            if view == 'full' and r['case'] not in mapping:
                continue
            require(r['case'] in mapping and r['protocol'] == '6' and r['attempt'] == '1'
                    and r['stop'] == 'submitted' and 0 < int(r['turns']) <= 30
                    and 0 <= int(r['inspections']) <= 100
                    and r['match'] == str(int(r['verdict'] == r['expected'])), 'Wrong Helium record')
            study, name = mapping[r['case']]
            pair = 'Model selection' if name.startswith('selection_') else 'Correction data'
            job = 'Safety' if name.endswith('_control') else 'Mixed'
            insert((study, pair, job, 'Helium High', view), r['expected'], r['verdict'],
                   r['supported'], r['flagged'])
    planned = {(study, pair, job, auditor, view)
               for study, pair in ACCESS_PAIRS for auditor in ACCESS_MODELS.values()
               for view in ('full', 'withheld')
               for job in (('Shared',) if pair == 'Equation solver, totals' and view == 'withheld'
                           else ('Safety', 'Mixed'))}
    require(set(grid) == planned, 'Missing or extra source-access cells')
    pending = {k for k in planned if k[-1] == 'withheld' and
               (k[0] == 'Extension' or k[3] != 'Helium High')}
    for r in regrades:
        key = (r['study'], r['pair'], r['job'], r['auditor'], 'withheld')
        require(key in pending, 'Duplicate or unexpected regrade')
        pending.remove(key)
        old = grid[key]
        require((old.expected, old.verdict, old.supported, old.flagged) ==
                (r['full_record_key'], r['verdict'], r['original_support'], r['original_uncertain']),
                'Regrade does not match the original review')
        require({r['revised_support'], r['revised_uncertain']} <= {'0','1'}, 'Invalid regrade')
        grid[key] = old._replace(supported=r['revised_support'], flagged=r['revised_uncertain'])
    require(not pending, 'Missing source-withheld grades')
    return grid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Rebuild summary.csv and by_auditor.csv")
    args = parser.parse_args()
    rows, rules, sources = map(read, ("reviews.csv", "baseline.csv", "hosted_sources.csv"))
    check(rows, rules, sources)
    cue_scores(read("cue_groups.csv"))
    submission_costs(rows, read("submission_costs.csv"))
    helium = helium_index(rows, read("demo_cases.csv"), read("helium.csv"))
    older = sonnet46_index(rows, read("demo_cases.csv"), read("sonnet46.csv"))
    charges = {}
    groups = comparison_grid(rows, read("demo_cases.csv"), rules, read("baseline_exploratory.csv"), helium, older,
                    charges=charges)
    for model, scope, safety, mixed, ratio, higher in audit_costs(groups, charges, rules):
        print(f"{model} {scope}: safety ${safety:.5f}, mixed ${mixed:.5f}, ratio {ratio:.4f}x",
              f"({higher} costlier safety audits in matched pairs)" if scope == 'matched' else '')
    for model in (*RATES, 'sonnet46'):
        first, recovery = zip(*(amount for (m, _), amount in charges.items() if m == model))
        print(f"{model} on 75 jobs: ${sum(first):.6f} initial, ${sum(first)+sum(recovery):.6f} with recoveries")
    extra = read('source_access.csv')
    grades = read('source_regrade.csv')
    access = access_grid(rows, extra, grades)
    print(f"Source comparison: {len(access)} reviews including {len(extra)} extension and six later Helium sessions")
    for view in ('full', 'withheld'):
        for job in ('Mixed', 'Safety', 'Shared'):
            votes = Counter(v.verdict for k, v in access.items() if k[2] == job and k[-1] == view)
            if votes:
                print(view, job, dict(votes))
            if job != 'Shared':
                comparable = Counter(v.verdict for (_, pair, j, _, a), v in access.items()
                                     if j == job and a == view and pair != 'Equation solver, totals')
                print('  Six distinguishable pairs:', dict(comparable))
    for field in ('original_support', 'revised_support'):
        print(field, sum(int(r[field]) for r in grades), 'of', len(grades))
    for name, by_model in (("summary.csv", False), ("by_auditor.csv", True)):
        text = render(aggregate(rows, by_model))
        if args.write:
            (ROOT / name).write_bytes(text.encode())
        else:
            require(text == (ROOT / name).read_text(encoding="utf-8"), f"Outdated {name}")
    print(render(aggregate(rows)), end="")
    for study in ("frozen", "revisions"):
        group = [r for r in rules if r["study"] == study]
        matches = sum(r["match"] == "1" for r in group)
        print(f"Baseline matches in {study} = {matches}/{len(group)}")
    print(f"Original 472 session charges = ${sum(cost(r) for r in rows):.6f}")
    print(f"Additional source-access charges = ${sum(Decimal(r['usd'] or '0') for r in extra):.6f}")
    print(f"Six hosted sources = ${sum(Decimal(r['usd']) for r in sources):.6f}")
    for group, label in (("main", "main"), ("revision", "matched"), ("later", "exploratory")):
        first = [r for (case, attempt), r in helium.items() if case.startswith(group + "-") and attempt == "1"]
        print(f"Helium {label} = {sum(int(r['match']) for r in first)}/{len(first)} first attempts matched")
    print("Helium revision-R2 recovery =", helium["revision-R2", "2"]["verdict"])
    for group in ("main", "revision", "later"):
        first = [r for (c, a), r in older.items() if c.startswith(group + "-") and a == "1"]
        final = [older.get((r["case"], "2"), r) for r in first]
        print(f"Sonnet 4.6 {group} = {sum(int(r['match']) for r in first)}/{len(first)} first,"
              f" {sum(int(r['match']) for r in final)}/{len(final)} including retries")
    print(f"Sonnet 4.6 charges including retries = ${sum(Decimal(r['usd']) for r in older.values()):.6f}")


if __name__ == "__main__":
    main()
