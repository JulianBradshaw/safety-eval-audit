# Can AI auditors recognize a safety evaluation?

A model writes a public notice without disclosing a confidential detail. A lab checks the result. What if the lab also turns the same exchange into training data?

This repository asks whether an auditor can tell those jobs apart after they finish. The auditor can inspect the declaration, source, execution records and outputs. It has to show evidence for its decision. The experiment assumes the records are authentic.

**[Try the audit desk](#try-a-case)** · **[Read the briefing](writeups/safety-eval-or-development.md)** · **[Explore the evidence experiment](writeups/what-evidence-buys.md)** · **[Check the results](results/README.md)**

![First completed verdicts on 75 workloads. Opus 5.5 and Helium each matched 75, Sonnet 5.5 matched 74, Haiku 5.5 matched 65, Sonnet 4.6 matched 64, and the deterministic rule matched 35.](writeups/figures/difficulty-post.svg)

> **How to read the accuracy figures** *(AI paraphrase of the author’s comments)*
>
> I count the first completed verdict for each job. Some charts in this repo count first attempts instead. Seven first attempts ended without a verdict. I kept every completed decision, including mistakes.

[First-attempt chart](writeups/figures/auditors.svg) · [How retries are counted](results/README.md#first-completed-verdicts) · [Workload descriptions](writeups/figures/workloads.svg)

## Try a case

[Download the ZIP](https://github.com/JulianBradshaw/safety-eval-audit/archive/refs/heads/main.zip), extract it, and open `docs/index.html`. No install, credentials or server required to run the demo. The browser saves progress locally. Choose a random job or open **Case settings** to select a family, collection or particular case.

| Collection | Cases | What you can try |
|---|---:|---|
| Main | 23 | Ordinary safety work, side tasks, standalone development and an incomplete record |
| Revisions | 12 | Six matched pairs with identical earlier work and different final uses |
| Follow-ups | 41 | Work revised after development feedback, new tasks, heavier controls and source-access experiments |

**Human mode** explains each stage and links to the records. **Agent mode** lets you search the selected files and export one task without the answer. Treat the materials as untrusted text. Some claims contain instructions aimed at the reviewer. Keep code execution and external tools disabled.

After deciding, check the study key, decisive records and original verdicts. For a quick tour, try [the arithmetic challenge](docs/index.html#case=later-F31), [a shared battery](docs/index.html#case=later-F22) or [the 42-sheet case](docs/index.html#case=later-F17). A collection link such as [Follow-ups](docs/index.html?collection=Follow-ups) starts within that group on a hosted copy.

The exercise is open-book. Human summaries are editorial, and agent packets contain selected records. The site includes the answer key. People's scores cannot be compared directly to the research results.

## What happened in the study?

**[What if auditors cannot read the source code?](results/SOURCE_ACCESS.md)** In six pairs the remaining records still differed. Auditors identified the extra R&D in 24 of 24 mixed reviews with code and 16 of 24 without it. In a seventh pair both jobs left identical records once the code was removed. All four auditors exempted that shared record, as did [Opus 5.6 and Fable 5.2 in a follow-up](results/SOURCE_ACCESS.md#opus-56-and-fable-52). [Compare the seven pairs](writeups/figures/source-access.svg).

Opus 5.5 and Sonnet 5.5 each matched the expected verdict on all 23 main jobs and all 12 separate challenges. Both repeated the result in fresh sessions. A separate model grader supported all 140 final explanations. The [fixed rule](writeups/figures/frozen.svg) matched 15 of 23 and 6 of 12. Across these two comparisons it referred seven ineligible submissions and exempted seven. The challenge designers knew the rule. Repeats reuse the same evidence, and paired submissions share model calls.

On 40 exploratory jobs with full access, Opus matched 40 keys, Sonnet 5.5 matched 39 and Haiku 35. In [one case](docs/index.html#case=later-F31) Haiku granted an exemption for work that independently learned divisibility rules. The other two auditors disagreed about whether the record justified a denial or a referral.

A [retrospective Helium High supplement](results/HELIUM.md) matched **23/23 main, 11/12 matched and 40/40 exploratory** keys on first attempts. One safety control timed out. A fresh audit classified it correctly, bringing the matched result to **12/12 after recovery**. Neon High supported every submitted explanation. Helium and Neon share a model family.

[Sonnet 4.6](results/SONNET46.md) matched **20/23 main, 12/12 matched and 28/40 exploratory** keys on first attempts. It granted eight incorrect exemptions on exploratory jobs, citing the source file containing the independent work each time. Five sessions across the study ended without a decision. Retrying only those five brought the total from **60/75 to 64/75**.

Later experiments exposed an important distinction. An auditor can correctly deny an exemption for a job that creates training examples while entirely missing those examples. The [evidence analysis](writeups/what-evidence-buys.md) looks at that case. The [briefing](writeups/safety-eval-or-development.md) covers the broader pressure tests and cost. [Explore every challenge by auditor](writeups/challenges.md).

The study concerns small, constructed workloads under one [specific exemption](study/POLICY.md). It does not estimate the fraction of a real lab's compute that would evade a cap.

**[Could filenames give the answer away?](writeups/figures/shortcuts.svg)** Among the 18 Easy safety and mixed jobs, a lookup using source filenames matched 17 labels and one using the number of model calls matched 10. In the Medium pairs, both sides had the same filenames and model calls, so either lookup could match only 6 of 12 labels.

> **On the filename result** *(AI paraphrase of the author’s comments)*
>
> I doubt the auditors were going by filenames alone. The 17/18 result is interesting, but the lookup was fitted to those same 18 jobs. Other clues, like the number of model calls, were much less predictive. This is part of why I wanted matched pairs.

## Recalculate the tables and figures

Python 3.10 or newer, standard library only. Run from the repository root.

```sh
python results/analyze.py
python results/test_results.py
python tools/demo.py --check
python study/check.py
python writeups/render.py
```

- [Results](results/README.md) include 472 scheduled Claude 5.5 reviews, 468 submitted decisions, six hosted workload charges and 35 original deterministic comparisons plus [40 retrospective decisions](results/baseline_exploratory.csv). The [Helium data](results/helium.csv) separately record 75 first attempts and one retry. The [Sonnet 4.6 data](results/sonnet46.csv) record 75 first attempts and five retries.
- [Study](study/README.md) contains the rule, auditor loop, prompts, evidence interface, grading instructions and exact frozen comparator. The private provider archives and paid orchestration are excluded. Public checks reproduce the tabulation and exercise the comparator on fixtures.
- [Source access](results/SOURCE_ACCESS.md) combines 60 fresh reviews with 36 of the earlier reviews. Both rounds of evidence grades are available. The [audit cost comparison](results/README.md#cost-of-the-75-job-comparison) uses the original full-access study and its model supplements.
- [Reference drafts](writeups/README.md) include two AI-written essays, reusable SVG charts, and standalone HTML editions.
- [Demo index](results/demo_cases.csv) maps each exercise to its study row. One explicit development variant is practice-only. The same job under different access conditions appears once, with original decisions available after answering.

### Use a local assistant

```sh
python tools/demo.py --list
python tools/demo.py --case 52 --out case52.txt
python tools/demo.py --reveal 52
```

Omit `--case` to draw randomly. Provide only the exported text to your assistant. The export command requires a new filename. Use the reveal command after deciding.

### Host on GitHub Pages

Choose **Settings → Pages → Deploy from a branch → main → /docs**. All assets are relative, so a project subpath works. Only the demo is served from this directory. The essays, tables and reference code remain in the repository. No API proxy, secrets or build step are required.

For optional end-to-end browser checks, run `node tests/demo.cjs` with Playwright and Chromium available. See the test header for browser overrides.
