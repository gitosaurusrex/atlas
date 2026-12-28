# Chat evaluation: Qwen3.5-2B zero-shot

Model: `local:Qwen3.5-2B-Q4_K_M.gguf`. Embeddings: `BAAI/bge-small-en-v1.5`. Retry on invalid: off. Hardware: 4 vCPU Intel(R) Xeon(R) Processor, no GPU. Run at 2026-12-27T14:07:46+00:00.

> One run per configuration on synthetic projects shows a direction, not a settled accuracy rate. Results come from a simulator whose stories were designed by hand, and the questions were drafted from that simulator's facts, so real-project validation is still open (ATLAS issue #10). Citation support comes from a small NLI model and is a proxy.

| metric | value |
|---|---|
| questions | 107 |
| outcomes (answer / decline / fallback) | 75 / 22 / 10 |
| retrieval recall@12 (mean) | 66% (62 questions) |
| citation validity (before dropping) | 99% (214/216) |
| citation support (NLI) | 25% (37/146) |
| key-point recall (fuzzy) | 50% (55/110) |
| decline precision | 100% (22/22) |
| decline recall | 69% (22/32) |
| false-decline rate (answerable) | 0% (0/75) |
| fallback rate | 9% (10/107) |
| time leakage (answers stating a later fact) | 0% (0/107) |
| future questions declined | 69% (11/16) |
| time to first token, median / p90 | 6.2 s / 8.3 s |
| total time per question, median / p90 | 11.4 s / 19.6 s |

By question type (right kind of reply: an answer when one was expected, a decline when one was):

| type | questions | right kind of reply | key points |
|---|---|---|---|
| changed_this_week | 16 | 94% (15/16) | 41% (9/22) |
| decline_future | 16 | 69% (11/16) | – |
| decline_scope | 16 | 69% (11/16) | – |
| follow_up | 14 | 100% (14/14) | 100% (14/14) |
| red_epics | 13 | 100% (13/13) | 89% (16/18) |
| waiting_on | 16 | 100% (16/16) | 38% (6/16) |
| why_at_risk | 16 | 88% (14/16) | 25% (10/40) |
