# Chat evaluation: dry-run responder

Model: `dry-run`. Embeddings: `BAAI/bge-small-en-v1.5`. Retry on invalid: off. Hardware: 4 vCPU Intel(R) Xeon(R) Processor, no GPU. Run at 2026-12-27T13:42:33+00:00.

> One run per configuration on synthetic projects shows a direction, not a settled accuracy rate. Results come from a simulator whose stories were designed by hand, and the questions were drafted from that simulator's facts, so real-project validation is still open (ATLAS issue #10). Citation support comes from a small NLI model and is a proxy.

| metric | value |
|---|---|
| questions | 107 |
| outcomes (answer / decline / fallback) | 86 / 21 / 0 |
| retrieval recall@12 (mean) | 66% (62 questions) |
| citation validity (before dropping) | 100% (86/86) |
| citation support (NLI) | 100% (83/83) |
| key-point recall (fuzzy) | 22% (24/110) |
| decline precision | 100% (21/21) |
| decline recall | 66% (21/32) |
| false-decline rate (answerable) | 0% (0/75) |
| fallback rate | 0% (0/107) |
| time leakage (answers stating a later fact) | 0% (0/107) |
| future questions declined | 62% (10/16) |
| time to first token, median / p90 | n/a |
| total time per question, median / p90 | 0.1 s / 0.4 s |

By question type (right kind of reply: an answer when one was expected, a decline when one was):

| type | questions | right kind of reply | key points |
|---|---|---|---|
| changed_this_week | 16 | 100% (16/16) | 23% (5/22) |
| decline_future | 16 | 62% (10/16) | – |
| decline_scope | 16 | 69% (11/16) | – |
| follow_up | 14 | 100% (14/14) | 100% (14/14) |
| red_epics | 13 | 100% (13/13) | 0% (0/18) |
| waiting_on | 16 | 100% (16/16) | 6% (1/16) |
| why_at_risk | 16 | 100% (16/16) | 10% (4/40) |
