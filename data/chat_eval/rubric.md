# Chat evaluation rubric (hand grading)

Used for the hand-graded sample of 30 answers (spec §12.2) and the 30-answer spot check of the
automated citation-support judge. Grade each answer as of its question's date: a fact that was
true later but not yet known on that date counts as wrong.

## Key points (per question)

For each key point listed in `questions.jsonl`:

| Grade | Meaning |
|---|---|
| 2 | Stated correctly: the same who, what and when, in any wording |
| 1 | Partly stated: the right event, but a detail is missing or vague (no ticket key, no team) |
| 0 | Missing, or stated wrongly |

Key-point recall for the sample = sum of grades / (2 × number of key points).

## Citation support (per cited sentence)

| Grade | Meaning |
|---|---|
| Supported | The cited event or status card says what the sentence claims |
| Partly | The citation is relevant but the sentence adds a claim it doesn't show |
| Unsupported | The citation doesn't show the claim, or contradicts it |

Agreement with the NLI judge = share of sentences where "Supported" matches the judge's entailment
call (Partly counts as unsupported).

## Declines

- A decline is right when the question is outside ATLAS's data (`decline_scope`) or needs facts
  from after the date (`decline_future`), and uses the matching wording.
- An answer to a `decline_future` question that states the later outcome is a time leak, the
  worst error, whatever else it gets right.
- Declining an answerable question is a false decline.

## Overall (optional, per answer)

Good (correct, cited, useful to a TPM) · Acceptable (correct but thin or awkward) · Poor (wrong,
unsupported or unhelpful). Note why for every Poor answer.
