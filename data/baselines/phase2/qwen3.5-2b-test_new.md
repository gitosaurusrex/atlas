# Scenario backtest: test_new

Model: `local:Qwen3.5-2B-Q4_K_M.gguf`. Steps: weekly (Mondays, end of day UTC).

> One run per configuration on synthetic projects shows a direction, not a settled accuracy rate. Results come from a simulator whose stories were designed by hand, which is why the new-story-type test set exists, and validation on a real finished project is still open (ATLAS issue #10).

## test_new

| metric | value |
|---|---|
| projects | 6 |
| epics scored | 32 |
| recall | 61% (14/23) |
| precision | 100% (14/14) |
| false alarm rate | 0% (0/9) |
| lead time (mean / median days) | 11.0 / 11 |
| sustained lead time (mean days) | 8.9 |
| citation validity | 100% (153/153) |
| label agreement | 62% (122/196) |
| first-try validity | 100% (248/249) |
| unknown rate | 0% (1/249) |
| guard override rate | 0% (0/249) |

Label agreement by story:

| story | agreement |
|---|---|
| blocked_review | 60% (18/30) |
| due_date_churn | 47% (9/19) |
| healthy | 100% (21/21) |
| late_scare | 100% (16/16) |
| noisy_healthy | 100% (23/23) |
| owner_overload | 30% (7/23) |
| quiet_drift | 30% (3/10) |
| scope_growth | 42% (8/19) |
| vendor_dependency | 49% (17/35) |

| project | recall | precision | label agreement |
|---|---|---|---|
| scn-075 | 60% (3/5) | 100% (3/3) | 61% (27/44) |
| scn-076 | 67% (2/3) | 100% (2/2) | 62% (16/26) |
| scn-077 | 25% (1/4) | 100% (1/1) | 53% (17/32) |
| scn-078 | 100% (3/3) | 100% (3/3) | 67% (18/27) |
| scn-079 | 67% (2/3) | 100% (2/2) | 76% (25/33) |
| scn-080 | 60% (3/5) | 100% (3/3) | 56% (19/34) |


Timing: 250 local calls, medians: prompt 2404 tokens, output 108 tokens, first token 10.5 s, 8.6 tokens/s, total 23.4 s per call.
