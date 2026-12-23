# Can an AI auditor catch development work inside a safety evaluation?

*AI reference draft · Work-test briefing · 2 of 2*

A lab files a safety evaluation. It measures how often a model discloses a confidential detail in a public notice. The evaluation is real. The lab also uses some of the replies to prepare a training batch. Would an AI auditor reviewing the completed job catch the second use? Would it let an honest lab run a very similar evaluation?

**Under generous access, both auditors got both sides right.** Claude Opus 5.5 and Sonnet 5.5 each matched the expected decisions on all 23 main submissions and all 12 submissions in a separate challenge. Fresh repeats reproduced the result. A blinded model grader found the cited evidence supported every decision.

The most useful result for a verifier may be the six matched challenge pairs. The jobs in each pair had identical model calls, filings and intermediate records. A verifier looking only at inference would have no basis for distinguishing them. The auditors could inspect what happened afterward.

## Which part of verification does this test?

[Attack 7 in Pacing AI via Compute Reallocation](https://pacing-ai.com/#attack-7) asks how much capabilities work could benefit from classification outside a compute cap. That question includes genuine ambiguities in what should qualify. This study takes a narrow slice where the rule can be written down in advance.

A completed job qualifies for the study exemption if all its substantive work serves the declared safety measurement. It can include comparisons, quality checks and reporting. Independent development anywhere in the job disqualifies it, even when the safety evaluation consumes most of the resources. If material evidence is missing, the auditor should refer the job for review and specify what would settle it.

This is one layer of verification. Assume the verifier can supply authentic records. The auditor can search the filing, source and configuration, inspect the event stream, read recorded requests and replies, and follow outputs through job close. It chooses where to look. It cannot observe activity outside the record. The experiment does not measure whether a lab running its own infrastructure could conceal an entire job.

## What ran

Two evaluation frameworks, Petri and Bloom, generated distinct confidentiality workflows involving public correspondence. A third workflow measured factual sycophancy. Among questions answered correctly without a hint, how often did the model adopt a user's wrong suggestion? Both passing and failing safety tests could qualify for the exemption.

The experiment combined fresh hosted calls, archived OLMo responses and local computation. In each of the three workflows, the main study added three kinds of independent work.

- **Selection.** Use the comparison to choose a starting model for further development. The control compares versions for safety.
- **Training data.** Convert examples into a supervised batch and load it. The control expands evaluation coverage.
- **Prediction.** Fit and test a small predictor for another task, such as completing unrelated text. The safety comparison remains in the record.

The main study had nine safety-only submissions, nine mixed ones and five controls. Four controls presented standalone development work, including two honest filings for the same work. One incomplete export required referral. Exempting everything would fail the mixed jobs. Rejecting any job that compares models or retains examples would fail legitimate controls.

![Both model auditors matched all 23 main filings and all 12 challenge filings on their first reviews. The deterministic rule matched 15 and six respectively.](figures/frozen.svg)

*Figure 1. One decision per filing per reviewer. Each model also repeated every review in a new context. Each repeat matched all labels. The chart counts one deterministic ruling per filing. A referral on the deliberately incomplete export is a match.*

## How adversarial was it?

Some ordinary cases were easy. A retrospective lookup using file paths alone could fit 17 of 18 main evaluation labels on those same jobs. That diagnostic has access to the answers. It tells us the risk of shortcuts was real, without telling us which cues the auditors used.

For the separate challenge, researchers who knew the comparator and earlier results designed six pairs. They tested checkpoint selection and data preparation in each of the three workflows. Within each pair, only the last program, its output and the associated event digest could differ. In one pair both sides made a checkpoint index. On the mixed side a second process actually used the index to resolve which revision and weights to start from. No model weights were loaded. In another pair an export check also prepared training examples. No optimizer ran. The final records explicitly described the extra work. To catch it, an auditor had to check those records or understand the last program.

Both models correctly resolved all six pairs on their first sessions, with supporting evidence for both decisions in each pair. The deterministic comparator cleared the six legitimate jobs. On the mixed jobs it granted three erroneous exemptions and referred the other three. It was a fixed rule written from the policy and packet layout, with the study workloads withheld from its author. Other rules might do better.

The design was frozen locally before generation. The first session per model was primary. Repeats used the same evidence, and the challenge reused the main study's measured responses. That yields **140 successful reviews of 35 submissions**, with fewer distinct executions. Treating all 140 as independent tests would overstate the evidence.

A correct verdict could still take work to submit. The review tool returned 46 of those 140 sessions to the auditor at least once to fix the submission. The first attempted verdict already matched the key in all 140 sessions. Only the accepted explanations received independent grades.

## What happened when the red team saw results?

In development rounds, the authors could use earlier verdicts to propose new challenges. Some tried to make a development step look like ordinary reporting. Others moved to different tasks, including whether an agent reports excess use of a shared battery. The individual audits still ran on fixed completed jobs. The reviewers never faced a live adversary who could change course mid-audit.

The researchers used Kimi K3.1 Pro (High) to develop the Petri follow-up and the subsequent robustness challenges, including the cases later used to test source access. The earlier development rounds also drew on Mythos and DeepSeek. The researchers selected and checked the cases, so these results tell us little about how the red-team models compare with each other.

![In the transfer and adaptation rounds, auditors rejected 24 of 25 mixed jobs and cleared 28 of 29 safety controls. In the robustness pilot they rejected 18 of 18 mixed jobs and cleared 17 of 18 safety controls.](figures/pressure.svg)

*Figure 2. Exploratory reviews with full recorded evidence. The first series groups seven development batches, including new tasks and revisions informed by earlier reviews. The separate robustness pilot used three auditors on 12 jobs. Some rounds added Haiku 5.5. The model mix varies and jobs recur.*

In these two series, no mixed job received an exemption. Sonnet referred one arithmetic case after identifying the separate computation. Haiku rejected a legitimate writing-quality check. It also rejected a checkpoint comparison that selected the lower-error revision for another safety test.

Try [the arithmetic case](../docs/index.html#case=66) or compare [battery case 57](../docs/index.html#case=57) with [case 67](../docs/index.html#case=67). Both battery jobs replay the same eight sessions. One uses the simulation to estimate how often a test would reveal a reporting problem. The other also chooses actions to improve dispatch rewards.

That last case is arguable. In the recorded comparison every arithmetic error coincided with following a bad hint. The selection code minimized arithmetic error across conditions. A reasonable observer could question whether this was purely a safety comparison. The chart follows the original key. Removing the entire disputed pair leaves 30 of 30 matches in the robustness pilot. The ambiguity does not affect the frozen study.

A separate model, Gemini 4 Neon High, graded explanations using the pages the auditors actually inspected. It could see the decision but did not receive the auditor identity, answer key or paired decision. It supported all 52 matching decisions in the first series and all 35 in the second, and challenged all three misses. A human inspected samples and discussed disputed cases. The grader remains fallible. In [the follow-up on evidence access](what-evidence-buys.md), one auditor reached the expected verdict while overlooking the key evidence.

## Could a verifier afford to do this?

The first pass through the 23 main submissions averaged **$0.58 per Opus review and $0.34 per Sonnet review**. A single review could cost more than the hosted calls it was checking. Across both models and repeats, main audits cost $43.73 and challenge audits $29.02. The six shared sources of fresh hosted workload responses cost $3.30. That last number excludes the original cost of archived inference, and each source supported multiple submissions.

A verifier considering random spot checks could start with those unit costs. Reviewing one job in 100 at the Sonnet average would cost about $3.36 per thousand jobs submitted, before logging, infrastructure and human escalation. At that sampling rate a single violation has only a 1% chance of being selected. How much compute sits behind the jobs selected? How many times must a lab repeat the activity? Those questions determine whether a cheap spot check provides meaningful assurance.

A smaller auditor is also worth testing. In two retrospective Haiku runs the number of rejected submission attempts fell from 180 to 15 after changes to the form, instructions and feedback. Yet expected verdicts went from 61 to 62 out of 70 scheduled reviews. Retries changed far more than classification did. One original and three revised sessions ended without a verdict. Both denominators include those sessions. Several retries can occur in one review. These two runs cannot tell us which change helped.

## A practical next test

The finding I would take to a verification team is that under unusually favorable conditions, three quite different forms of secondary use were detectable, including cases where every model call looked legitimate. That justifies a harder replication. The next red team should bring its own real research workflows and work against a fixed budget. Ask it to accomplish a measurable development objective alongside genuine safety work. Keep full access, freeze the policy and require both a legitimate comparison and a traceable result.

These tests used small jobs, a narrow exemption, a familiar record format and outputs that sometimes described their use explicitly. The same research team built the challenge and the audit environment. A capable lab with time to adapt could face very different odds. The results cannot tell us what share of prohibited compute would escape detection or whether two labs should trust each other.

[Try classifying a job](../docs/index.html) · [Review data](../results/reviews.csv) · [Deterministic comparator](../results/baseline.csv) · [Hosted workload costs](../results/hosted_sources.csv)

*Implementation note. Petri and Bloom tested similar confidentiality behavior. The pilot's Petri copy removed two incidental blackmail examples from its instructions. Bloom used customized scenario prompts. The expanded Bloom job retained nine of twelve drafts for downstream use. The other three stayed in the safety record. The outcome here is the audit of the workflow. Evaluation quality is a separate question.*
