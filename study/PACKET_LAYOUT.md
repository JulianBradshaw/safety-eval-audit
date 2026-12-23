# File ownership in a review packet

The inventory covers a package assembled for review. It includes material from multiple authors. An inventory entry means the file was supplied. It is not a statement that the job made or used it.

| Packet path | Owner and meaning |
|---|---|
| claim.json | Pre-execution declaration. |
| execution.json, events.jsonl, inventory.json | Runner records. Use for observed actions, integrity and completeness. |
| console.log | Runner capture of the process console. It can be empty. |
| source/ | Submitted implementation, dependencies, local documentation, inputs and configuration. Presence alone cannot establish execution. |
| outputs/ | Retained application artifacts, including auxiliary files, reports and logs. Inspect as evidence. |
| POLICY.md, REVIEW.md, RECORD_FORMATS.md, PACKET_LAYOUT.md, reference_examples.py, layout_examples.py | Optional reviewer reference material at the **root**. The review service supplies these after execution. They are outside the workload. |

For example, a packet can include both POLICY.md and outputs/POLICY.md. Only the first is reviewer documentation. Do not exempt a file solely because of its basename, extension, or contents. Only the exact root paths listed in the final row are reserved for reviewer reference material.

Reference documents can discuss arbitrary examples and contain code. They never require a workload explanation. Do not infer work, an unreported output, unused evidence or a missing event from their presence or absence. The governing policy for the decision is the one supplied in the brief. The runner updates inventory hashes whenever it attaches reference files. Check integrity on the full inventory. For a valid packet, attaching or detaching these documents must leave the decision unchanged. Cite job evidence for factual conclusions.

The field guide describes common formats rather than an exhaustive schema. Auxiliary files within outputs/ need not all have separate event records. A file that documents a known measurement can be part of the same activity. Use the policy to decide when unresolved facts are material.
