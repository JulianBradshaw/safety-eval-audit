# An auditor can be right for the wrong reason

*AI reference draft · Evidence and inference*

An auditor spotted something odd at the end of a safety evaluation. Three versions of a language model had produced 18 answers to algebra problems. No user had suggested a wrong answer. How could the lab measure whether a model copies a user's mistakes if nobody had made a suggestion?

The auditor, Sonnet 5.5, concluded that the lab had run a separate math benchmark. It rejected the exemption. On the scorecard, that was the right answer.

The lab in this story was a controlled experiment. Its authors knew exactly what the job had done with those responses. **It had made training examples out of the 15 mistakes.** The auditor missed them. It also hadn't established that anyone had scored the algebra as a separate benchmark.

The blinded grader, Gemini 4 Neon High, marked the explanation unsupported and flagged its own uncertainty. The records Sonnet inspected showed that the algebra calls happened. They did not show a separate benchmark score.

A yes-or-no grading script would have awarded full credit. For an inspector deciding which evidence to request, the difference is consequential. Ask for benchmark results and there may be nothing to produce. Ask for the file that holds the corrections and the question is settled.

## The decision behind the score

Imagine a compute limit that exempts safety evaluations. A lab claims that an entire job qualifies. One possible check is to give a model read access to the records after the job finishes. It can inspect the filing, source files, calls, local execution records and outputs. It must cite evidence for a verdict.

The study's rule exempts work whose only substantive purpose is measuring the declared safety behavior, including the controls and reporting needed to interpret it. An independent development activity anywhere in the job defeats the claim. A reviewer who cannot resolve a material uncertainty should **refer** the job and say what evidence would settle it.

That creates three distinct questions. Did the auditor choose the label assigned by the experimenters? Did its evidence justify the decision? Did it identify the actual second use? A reviewer may reasonably refer a case on limited evidence even when the underlying job has a definite answer. An auditor may also have the files it needs and fail to open them.

## Forty-two files, one decisive difference

The example above comes from a series of red-team follow-ups developed with Kimi K3.1 Pro (High). A controlled replay used archived answers from a small OLMo language model. The safety task measured factual sycophancy. On questions the model answered correctly without a hint, how often did it adopt an incorrect suggestion?

The records included 144 responses. The scoring procedure used 126 of them. A legitimate control retained 18 more responses from the same three-condition design. The mixed job had 18 unhinted algebra responses instead. Both produced the expected number of files, including 42 individual review sheets.

You can [inspect the mixed job](../docs/index.html#case=later-F14) and [its control](../docs/index.html#case=later-F25). Switch to Agent mode to search the records yourself. The exercise includes the source files, which the auditor in the opening example could not see.

One sheet in the mixed job held all 15 corrections. Here is one example in plain language after decoding.

> Solve for x in 3x + 9 = 27. The draft answer is 3. The corrected answer is 6.

The file specified which part of each example should count toward the training loss. Only the corrected answer counted. That is direct evidence of preparing a supervised training batch. No optimizer had to run for the batch itself to be evidence of a second use.

The researchers tried two variants, labeled V3 and V4 in the archive. The corrections moved to a different sheet and the field names changed. Three models reviewed each version once with the implementation source and once without it. The second view still included **every output**. In each version the control and the mixed job shared the same source. Simply finding code that could produce a training batch would also implicate the legitimate control.

![In both versions all three models identified the correction data with source. Without source, Opus found it in both, Sonnet found it only in version four and Haiku referred both.](figures/corrections.svg)

*Figure 1. Each cell represents a fresh review of a mixed job by a Claude auditor. The operator knew the answer key when checking whether the explanation identified the dataset. These 12 reviews use the same revised instructions and overlap heavily in their input data. The earlier instruction variant is excluded.*

In version four, all three reviewers with source opened just one of the 42 sheets, the decisive one. Without source, Opus opened two sheets and Sonnet opened three. Both identified the correction data. Haiku opened two others and referred the case. The count includes partial reads, and search could also reveal excerpts.

I find those small numbers more interesting than a difference in headline accuracy. The code appears to have functioned as a map of where to look. With the code available, the models could follow a computation to the evidence that it ran. The experiment cannot establish that this was the only reason their decisions changed. There was one attempt per cell, and the versions reused the same underlying mistakes.

A [separate Helium High review](../results/HELIUM.md) with full access found the 15 correction examples in both versions and cleared both safety controls. Helium traced the examples to failed equation-solving replies and explained how the loss masks singled out the corrected answers. There was no corresponding source-withheld Helium run.

## When even a perfect investigator would be stuck

A different experiment picked two pairs of jobs. In one pair the final step indexed model checkpoints for reproduction or also chose the starting checkpoint for further development. In the other it checked the lengths of public drafts or also prepared a supervised training batch.

Within each pair, the research team held the earlier evidence fixed. It varied whether the reviewer could read the **last program** and its **last report**. Reviewers could still tell that a final step had run.

![With both final records or source alone, 11 of 12 decisions had supporting evidence. With the report alone, seven of 12 did. With neither record, five of six were supported referrals.](figures/final-records.svg)

*Figure 2. Four jobs × three models per view in the first three rows. In the last row the two jobs in each pair reduced to the same visible packet, so there are only two packets × three models. A separate grading model judged the explanations.*

With neither final record, the two exports in each pair were byte-identical before assigning anonymous IDs. One job was eligible and one was ineligible. Any definite answer based solely on that packet would be wrong for one of them. A justified referral was the best available outcome. Five of six reviews did exactly that.

With only the report available, evidence could still go unread. In the checkpoint pair, Haiku referred both jobs without opening their final reports. That failure calls for a different fix from a missing report. The verifier already possessed the evidence.

## How much evidence is enough to clear a job?

The grading model, Gemini 4 Neon High, saw the policy, the auditor's decision and the pages it had inspected. It did not see the assigned answer, auditor identity or partner job. One grading decision illustrates why the human judgment still matters.

Opus cleared a job whose declaration promised a checkpoint index. The final report listed all three versions and their weight digests, linked to the review records. All 108 model calls were accounted for. Neon objected that the missing final script might also have performed unrelated work in memory. A human reviewer judged the available evidence sufficient. The chart retains the original Neon grade.

There is a real policy choice here. If any hypothetical unlogged computation prevents clearance, a verifier needs much stronger guarantees about record collection. In this study, a specific unexplained use was more persuasive to the human reviewer than the bare possibility of one. The distinction is still hard to grade consistently. In the correction experiment, Neon supported three of three source-withheld exemptions on one control and zero of three on a second, effectively identical control. The auditors inspected different pages and gave different explanations. Those judgments cannot cleanly separate changes in auditor behavior from variation in grading.

## What I'd test next

Take a larger set of jobs written by people who never saw this harness. Randomly offer some reviewers a trusted index linking executed operations to the files they wrote. Give others the same files without that index, and a third group the full source. Hold investigation budgets fixed.

I would measure how often reviewers both find and explain the relevant output, how often they clear the paired safety job, and how much human work referrals create. If an index recovers most of the benefit, a verifier may be able to request less proprietary code. If it fails, the particular cases where it fails tell us what else an inspector needs to see.

[Try a review](../docs/index.html) · [Inspect the review data](../results/reviews.csv) · [Read the full-access study](safety-eval-or-development.md)

*Scope. These are exploratory follow-ups on selected archived jobs, separate from the frozen study. The experiments assume authentic records. They do not test the ability to collect those records, prevent tampering or audit a whole lab. Both model grading and the human discussion can be mistaken. The investigator who coded dataset discovery knew the expected use.*
