# Backtest 1 (zero-shot gemma-4-E2B-it-Q4_K_M): atlas

10 steps every 7 days, Mon 05 Jan to Mon 09 Mar 2026 · model `local:gemma-4-E2B-it-Q4_K_M.gguf`

## Metrics

| Metric | Value | How it's computed |
|---|---|---|
| Lead time | 32.0 days (min 32, max 32) | Planned date minus first amber/red, for slipped epics that were flagged. |
| Sustained lead time | 32.0 days (min 32, max 32) | Planned date minus the start of the amber/red streak still running at the last step before it. |
| Recall | 100% (2/2) | Slipped epics flagged amber/red at some step before their planned date. |
| Precision | 50% (2/4) | Flagged epics (before their planned date) that actually slipped. |
| False alarm rate | 67% (2/3) | On-time epics that were flagged anyway. |
| Citation validity | 53% (95/178) | Cited evidence ids that exist and are linked to the epic as of the step, counting 83 made-up id(s) the validator dropped. |
| Failed assessments | 1 of 50 | Stored as 'unknown' after a second invalid reply or an API error. |
| Feedback | 0 useful, 0 noise | TPM verdicts recorded on this backtest's assessments. |
| Model calls | 44 ($0.00) | Estimated from token counts. |

## Per epic

| Epic | Planned | Delivered | Outcome | First amber/red before due | Sustained from | Verdict |
|---|---|---|---|---|---|---|
| ATL-1 Payments API | 20 Feb | 06 Mar | slipped 14 days | 19 Jan | 19 Jan | flagged 32 days early |
| ATL-2 Search revamp | 06 Mar | 13 Mar | slipped 7 days | 02 Feb | 02 Feb | flagged 32 days early |
| ATL-3 Onboarding flow | 27 Feb | 26 Feb | on time | 26 Jan | – | false alarm |
| ATL-4 Notifications service | 13 Feb | 12 Feb | on time | – | – | correctly quiet |
| ATL-5 Admin reporting | 13 Mar | 11 Mar | on time | 09 Feb | – | false alarm |

## Rating timeline

| Epic | 05 Jan | 12 Jan | 19 Jan | 26 Jan | 02 Feb | 09 Feb | 16 Feb | 23 Feb | 02 Mar | 09 Mar | 
|---|---|---|---|---|---|---|---|---|---|---|
| ATL-1 | 🟢G | 🟢G | 🟡A | 🟡A | 🟡A | 🟡A | 🔴R | 🟡A | 🟡A | ✅ | 
| ATL-2 | 🟢G | 🟢G | 🟢G | 🟢G | 🟡A | 🟡A | 🟡A | 🟡A | 🟡A | 🟡A | 
| ATL-3 | 🟢G | 🟢G | 🟢G | 🟡A | 🟡A | 🟡A | 🟡A | 🟢G | ✅ | ✅ | 
| ATL-4 | 🟢G | 🟢G | ⚪? | 🟢G | 🟢G | 🟢G | ✅ | ✅ | ✅ | ✅ | 
| ATL-5 | 🟢G | 🟢G | 🟢G | 🟢G | 🟢G | 🟡A | 🟡A | 🟡A | 🟢G | 🟢G | 

🟢G green · 🟡A amber · 🔴R red · ✅ completed · ⚪? failed. An epic counts as flagged when it was rated amber or red at a step strictly before its original planned date.
