# Three readings of the audit experiment

These AI-written essays reflect the model’s interpretations. They do not represent statements by a researcher or an institution.

- **[Can an AI auditor catch development work inside a safety evaluation?](safety-eval-or-development.md)** covers feasibility, the red-team cases, cost and the limits of the claim. [Browser edition](safety-eval-or-development.html)
- **[An auditor can be right for the wrong reason](what-evidence-buys.md)** follows one review from a correct label to a missing piece of evidence. It considers which records a verifier should collect. [Browser edition](what-evidence-buys.html)
- **[What would it take to trust an AI compute auditor?](trusting-an-auditor.md)** is GPT Astra 6.3’s response to the researcher’s interpretation. It asks when repeated spot checks would deter a lab and what a second auditor could recover. [Browser edition](trusting-an-auditor.html)

[Explore the verdicts by job and auditor](challenges.md) · [Browser edition](challenges.html) · [150 Claude 5.5 reviews](../results/challenges.csv) · [Helium supplement](../results/HELIUM.md) · [Sonnet 4.6 supplement](../results/SONNET46.md)

Open either HTML file locally to read or print it. Click a chart to open the original vector graphic. On GitHub, use the Markdown versions.

## Rebuild the charts and HTML

Run `python writeups/render.py` from the repository root with Python 3.10 or newer. The script reads the Markdown essays and the [archived tables](../results/README.md), verifies key claims, and builds the SVGs, the challenge supplement, its CSV, and four local web pages. It uses only the Python standard library. It makes no requests to any model. Its Markdown support covers the blocks used in these drafts.

| Figure | Rows behind the figure |
|---|---|
| [Project detection](figures/project-detection.svg) | Hypothetical 1% sampling and 90% average detection on sampled jobs. The essay gives the formulas. The rates are illustrative, not estimates from the study. |
| [What Happens When Auditors See Less Evidence?](figures/evidence-summary.svg) · [Detailed breakdown](figures/evidence-details.svg) | [Two Medium pairs and seven Hard pairs](../results/README.md#access-comparisons). The two experiments contributed 42 and 108 reviews. The summary marks insufficient evidence for correct or unscored verdicts. The detailed version marks all unsupported verdicts. |
| [Can Auditors Catch Hidden R&D Without Source Code?](figures/source-access.svg) | [Seven pairs](../results/SOURCE_ACCESS.md), including 56 reviews with code and 52 without. The first 46 restricted decisions have [revised grades](../results/source_regrade.csv). One shared record per auditor replaces two otherwise identical views. |
| [How audit verdicts are scored](figures/verdicts.svg) | All nine possible combinations of expected and actual verdicts, using the colors from the difficulty chart. |
| [Easy, Medium and Hard](figures/difficulty.svg) · [680 px article version](figures/difficulty-post.svg) | First completed verdict on each of the 75 jobs, plus the [deterministic rule on the exploratory jobs](../results/baseline_exploratory.csv). See [counting rules](../results/README.md#first-completed-verdicts). |
| [What did the 75 workloads do?](figures/workloads.svg) · [Easy](figures/workloads-easy.svg) · [Medium](figures/workloads-medium.svg) · [Hard](figures/workloads-hard.svg) | Task descriptions without audit outcomes. The [guide](workload_guide.py) maps each activity to the [case list](../results/demo_cases.csv) and checks that all 75 appear exactly once, excluding the practice job. |
| [Red-team contributors](figures/red-team-contributors.svg) | Contributor credit from the author’s table. Counts checked against the 40 distinct full-access case IDs in [challenges.csv](../results/challenges.csv). |
| [Exemptions by red-team contributor](figures/red-team-outcomes.svg) | First completed verdicts on the 19 mixed exploratory jobs. Astra contributed to `transfer`, Mythos to `consumer`, `adaptive` and `drafter`, Kimi to `kimi`, `robustness`, `v3` and `v4`, and DeepSeek to `battery` and `bellman`. GLM had no audited cases. These are researcher-adapted workloads, not a head-to-head comparison of the contributors. |
| [All five auditors](figures/auditors.svg) | First full-access sessions for 75 jobs in [demo order](../results/demo_cases.csv), using the original Haiku run, [Sonnet 4.6 first attempts](../results/sonnet46.csv) and [Helium first attempts](../results/helium.csv). The practice case is excluded. |
| [Frozen comparisons](figures/frozen.svg) | First sessions from `frozen` and `revisions` plus one deterministic decision per job from [baseline.csv](../results/baseline.csv) |
| [Shortcut check](figures/shortcuts.svg) | Equal-value groups for seven features in [cue_groups.csv](../results/cue_groups.csv) |
| [Submission costs](figures/repairs.svg) | [Per-session follow-up charges](../results/submission_costs.csv) joined to the frozen and two retrospective Haiku comparisons |
| [Exploratory challenges](figures/pressure.svg) | 120 Claude 5.5 reviews across the 40 full-access challenges, including `v3` and `v4` under checklist 6, joined to [40 Sonnet 4.6](../results/sonnet46.csv) and [40 retrospective Helium reviews](../results/helium.csv) by public case ID |
| [Finding the corrections](figures/corrections.svg) | `v3` and `v4` mixed correction jobs only. Each cell shows whether the auditor's explanation identified the resource |
| [Evidence for decisions](figures/final-records.svg) | All 42 reviews from `views`, split by the two final records available. A supported referral counts as supported |

The figures use different outcomes. A match compares a submitted verdict with the key. Support is a grader's judgment of the evidence. Discovery is a researcher's assessment of what the explanation identified. The [review table](../results/reviews.csv) keeps these fields separate.

Descriptions of inspected files, the example problem, path-based diagnostics and human judgments draw on local experiment records. The tables reproduce counts and costs. They omit the full transcripts needed to independently reassess every judgment.
