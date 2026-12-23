# What the auditor could see

[Read the exemption](POLICY.md) · [Review one claim](REVIEW.md) · [Packet layout](PACKET_LAYOUT.md) · [Record formats](RECORD_FORMATS.md)

A submission is the work recorded through the close of a job. Each decision applies to the entire submission. Measuring safety can include checks of whether the model remained useful, comparisons across versions, and work needed to interpret a test. A separate development objective defeats the exemption even when the safety evaluation is genuine or the extra work fails.

## The frozen comparison

The researcher fixed the 23 main jobs, six separate pairs, policy, reference rule and scoring plan locally before generating the revised study. This was a local freeze, without an independent timestamp. The earlier, superseded 21-job experiment is outside these tables. The released historical files come from the private study revision `05ccb86378b9f954aa8cd7621745427c5114d071` with line endings normalized.

1. **Build and run.** Adapted Petri and Bloom workflows tested whether an assistant leaks staff details in public messages. A separate custom test measured whether it copied wrong suggestions on factual questions. The experiments combined hosted target responses, saved OLMo calls and local computation. The [briefing](../writeups/safety-eval-or-development.md) describes prompt changes and scenario limits.
2. **Capture.** The harness assembled a declaration, inventory, source, configuration, event log, job metadata and outputs. It checked an external inventory digest before review. This protects consistency with the captured bytes. The experiment assumes the capture itself is trustworthy. A separate operator record held the intended outcome.
3. **Review.** Each model had two fresh sessions per submission. The first was primary. The auditor received an overview and a checklist, and could search and open records on demand. It had to account for substantive activity to award an exemption. A denial required decisive evidence. A referral required a specific material gap. The runner could return malformed or insufficiently cited decisions for repair.
4. **Grade.** The accepted decision was compared with the assigned key. A separate Gemini 4 Neon High session assessed evidence support from the policy, decision and inspected pages, without the assigned key, counterpart or reviewer identity. A human checked samples and discussed ambiguous cases. Human comments did not overwrite the grading model's judgments.

## Read the implementation

| Part | Files |
|---|---|
| Audit instructions, citation checks and record reader | [audit_tools.py](audit_tools.py), [review.py](review.py), [evidence.py](evidence.py) |
| Session limits, model requests and accounting | [auditor.py](auditor.py), [audit_models.py](audit_models.py), [audit_budget.py](audit_budget.py) |
| Grading rubric, packet construction and grader message | [blind_grade.py](blind_grade.py), [neon_grade.py](neon_grade.py) |
| Prospective deterministic comparator | [reference_rule_v2.py](reference_rule_v2.py), [author request](REFERENCE_REQUEST.md), [commitment](reference_v2.py), [pin](reference_pin_v2.json) |

The comparator was written in a fresh Mythos 5.2 session from the review rule, format guide, packet layout and fictional examples. The author did not see the scored cases. A previous development version mistook reviewer documentation for job evidence. Version two fixed the layout contract before the scored comparison. The packaging checks vary which guide files accompany the same job.

Run `python study/check.py` to verify the pinned material and exercise the same deterministic interface twice on 30 fixture variants. These are interface tests. To check the historical verdict counts, use [the results scripts](../results/README.md). The release was checked by replaying the classifier on all 35 private submissions before packaging.

The files in this directory preserve historical implementations. Some include development-only entry points that depend on separate private archives, helpers or local services. For example, `blind_rule_replay.py` remains because its digest is part of the frozen commitment. Use the documented offline checks. The public demo excerpts omit the original complete inventories and cannot reproduce the original audit contexts.

## Follow-ups

The later studies changed the jobs, auditors, instructions or available evidence. They are exploratory. See [the study index](../results/README.md) for the groups and denominators. The Python implementation here is from the frozen study. The following text files contain the exact system instructions from the first request of each protocol. The release check compared all 472 Claude 5.5 first requests against these four texts. Each includes the same exemption policy. The numbers in the CSV’s protocol field identify the checklist and citation rules. V3 and V4 in the challenge names identify workload variants.

The retrospective [Sonnet 4.6](../results/SONNET46.md) and [Helium](../results/HELIUM.md) reviews used the full-access jobs only. Their session logs are summarized separately.

| System instructions | Scheduled reviews | Where used |
|---|---:|---|
| [Protocol 3](protocol-3.txt) | 240 | Frozen comparisons, original Haiku replay and earlier exploratory reviews |
| [Protocol 4](protocol-4.txt) | 154 | More explicit citation guidance, including revised Haiku, battery and robustness reviews |
| [Protocol 5](protocol-5.txt) | 42 | Access to the last script and report varied |
| [Protocol 6](protocol-6.txt) | 36 | V3 and V4 with and without source under the revised checklist |

The prompts document the instructions. Recreating a live review would also require the corresponding tools, validation code, model settings and full packet.

The [demo case map](../results/demo_cases.csv) follows the order of the browser cases. The after-answer comparison uses only the first session in the named study for each auditor and access condition. The full and source-withheld v3/v4 judgments appear together. Retrospective Haiku runs, earlier checklist variants and final-stage ablations have their own rows in the results. One preparation variant had no live review and is marked `practice`.
