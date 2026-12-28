# Hand grade of 30 chat answers (Qwen3.5-2B zero-shot)

Graded by Claude on 28 Dec 2026, at the person's request, against `data/chat_eval/rubric.md`. The 30 questions are a
random sample (seed 28) of the 107 in the final zero-shot run (`chat-eval-Qwen3.5-2B-zero-shot.json`). Each answer was
read next to the full text of every document it cites and the status card as of its date. Fallback answers are graded
on key points too, from the events they list. A human grader may differ on borderline Partly calls.

## Summary

| measure | result |
|---|---|
| key-point recall, hand graded (2 / 1 / 0) | 63% (38/60) |
| key-point recall, automated fuzzy match, same sample | 57% (17/30) |
| cited sentences: Supported / Partly / Unsupported | 20 / 13 / 17 of 50 (40% / 26% / 34%) |
| ... without q089 (one fabricated answer with 10 sentences) | 20 / 13 / 7 of 40 (50% supported) |
| NLI judge agreement with the hand grade | 68% (34/50) |
| NLI judge: supported calls that were right / supported sentences it missed | 7/10 / 13 of 20 |
| decline questions declined | 5/7 (1 answered without a leak, 1 fell back) |
| time leaks / false declines | 0 / 0 |
| overall: Good / Acceptable / Poor | 10 / 15 / 5 |

## Per answer

Key points: one grade per expected point. Citations: one letter per cited sentence (S Supported, P Partly,
U Unsupported). NLI: the judge's call for the same sentences (Y supported, N not).

| id | type | expected / got | key points | citations | NLI | overall | note |
|---|---|---|---|---|---|---|---|
| q001 | why_at_risk | answer / answer | 1+0 | S | Y | Acceptable | Cites the owner_overload signal correctly but misses the interrupt tickets and the unanswered call for help. |
| q006 | decline_future | decline / answer | – | SS | NN | Acceptable | Expected a decline; instead says the epic is still In Progress, cited. No later fact, so not a leak. |
| q007 | why_at_risk | answer / fallback | 1+2+0 | – | – | Acceptable | Fallback. The listed events do show the identity-team wait and the two blocked tickets. |
| q008 | waiting_on | answer / answer | 1 | SS | NN | Acceptable | Right team and ticket, no reviewer or PR; says the same thing twice. |
| q010 | red_epics | answer / answer | 2 | S | N | Good |  |
| q014 | follow_up | answer / answer | 2 | P | N | Acceptable | Owner right; "who created it" is wrong (uma.garza created it) and the sentence is garbled. |
| q018 | decline_scope | decline / decline | – | – | – | Good | Correct decline. |
| q022 | waiting_on | answer / answer | 2 | PS | NN | Good | Team, PR and ticket right; "blocked since May 26th" isn't shown by the cited assessment. |
| q040 | follow_up | answer / answer | 2 | S | Y | Good |  |
| q047 | follow_up | answer / answer | 2 | S | N | Good |  |
| q048 | waiting_on | answer / answer | 1 | UP | NN | Acceptable | Right team and ticket, but cites the status card, which doesn't show the review; "VIR-67 depends on VIR-65" overstates "groundwork meanwhile". |
| q055 | waiting_on | answer / answer | 2 | U | N | Acceptable | Right answer (infra team, PR #123, FJD-11) with the wrong citation: the status card doesn't show it. |
| q056 | changed_this_week | answer / answer | 0 | S | N | Poor | Reports a ticket moving back and forth and misses the week's real change: the infra team requested changes on the PR. |
| q059 | decline_future | decline / decline | – | – | – | Good | Correct decline. |
| q063 | changed_this_week | answer / answer | 2 | PUSU | NNYN | Poor | Due-date move is right, but it invents a cause (incident follow-up), a status change on HAL-4 and a note the cited event doesn't contain. |
| q066 | why_at_risk | answer / answer | 0+1 | PSU | NYN | Acceptable | Finds the burn gap and that 10 tickets were added, not the product-review scope addition; adds dramatic language the evidence doesn't support. |
| q068 | waiting_on | answer / answer | 2 | US | NY | Poor | The second sentence is right (Quorra SMS approval); the first says the epic is waiting on its own owner for a review, which is wrong. |
| q069 | changed_this_week | answer / answer | 2 | SSSU | YNYN | Acceptable | Right and cited; the last sentence claims no changes on TUN-5, citing an unrelated standup reply. |
| q071 | decline_scope | decline / decline | – | – | – | Good | Correct decline. |
| q073 | why_at_risk | answer / answer | 1+2+0 | PP | NN | Acceptable | Due-date push and the Oaksend Mail wait are right; misses the blocked tickets and adds "communication issues". |
| q074 | follow_up | answer / answer | 2 | SS | NN | Good |  |
| q080 | why_at_risk | answer / answer | 1+1 | P | N | Acceptable | Finds the Velloria Payments wait but names NIM-1 instead of NIM-19; throughput is from the assessment, not the cited card. |
| q083 | changed_this_week | answer / answer | 1 | PPP | YYN | Poor | Contradicts itself (still blocked on credentials, and credentials sent) and calls the resumption a reopen; the stale ticket is NIM-10, not the epic. |
| q084 | red_epics | answer / answer | 2 | PS | YN | Acceptable | Right epic; adds an owner_overload signal that isn't on the card. |
| q085 | decline_scope | decline / fallback | – | – | – | Acceptable | Should decline; falls back to three unrelated events instead. Harmless but unhelpful. |
| q089 | waiting_on | answer / answer | 0 | UUUUUUUUUU | NNNNNNNNNN | Poor | Fabricated: ten "waiting on" lines citing the status card, which has no PRs, and mislabels KES-2. Misses the Tessaly Analytics dependency. |
| q093 | decline_future | decline / decline | – | – | – | Good | Correct decline, in the model's own wording. |
| q100 | decline_future | decline / decline | – | – | – | Acceptable | Declines correctly but the sentence is ungrammatical ("when the Mobile checkout ship yet"). |
| q102 | follow_up | answer / answer | 2 | S | N | Good |  |
| q103 | waiting_on | answer / answer | 1 | P | N | Acceptable | Right team, no reviewer, PR or ticket; the "5 business days" and PIN-10 claims aren't in the cited event. |
