# Scenario backtest: test

Model: `local:Qwen3.5-2B-Q4_K_M.gguf`. Steps: weekly (Mondays, end of day UTC).

> One run per configuration on synthetic projects shows a direction, not a settled accuracy rate. Results come from a simulator whose stories were designed by hand, which is why the new-story-type test set exists, and validation on a real finished project is still open (ATLAS issue #10).

## test

| metric | value |
|---|---|
| projects | 10 |
| epics scored | 50 |
| recall | 45% (13/29) |
| precision | 100% (13/13) |
| false alarm rate | 0% (0/21) |
| lead time (mean / median days) | 13.2 / 11 |
| sustained lead time (mean days) | 9.2 |
| citation validity | 100% (117/117) |
| label agreement | 70% (215/307) |
| first-try validity | 100% (387/387) |
| unknown rate | 0% (0/387) |
| guard override rate | 0% (0/387) |

Label agreement by story:

| story | agreement |
|---|---|
| blocked_review | 62% (23/37) |
| due_date_churn | 38% (14/37) |
| healthy | 100% (45/45) |
| late_scare | 100% (42/42) |
| noisy_healthy | 100% (62/62) |
| owner_overload | 36% (8/22) |
| quiet_drift | 20% (5/25) |
| scope_growth | 43% (16/37) |

| project | recall | precision | label agreement |
|---|---|---|---|
| scn-065 | 0% (0/3) | n/a | 38% (6/16) |
| scn-066 | 100% (1/1) | 100% (1/1) | 96% (26/27) |
| scn-067 | 50% (1/2) | 100% (1/1) | 83% (30/36) |
| scn-068 | 33% (1/3) | 100% (1/1) | 71% (22/31) |
| scn-069 | 50% (2/4) | 100% (2/2) | 59% (17/29) |
| scn-070 | 0% (0/3) | n/a | 48% (10/21) |
| scn-071 | 100% (3/3) | 100% (3/3) | 73% (36/49) |
| scn-072 | 50% (2/4) | 100% (2/2) | 56% (14/25) |
| scn-073 | 50% (2/4) | 100% (2/2) | 68% (21/31) |
| scn-074 | 50% (1/2) | 100% (1/1) | 79% (33/42) |


Timing: 387 local calls, medians: prompt 2460 tokens, output 106 tokens, first token 10.6 s, 8.7 tokens/s, total 23.1 s per call.
