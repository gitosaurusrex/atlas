# Label review sample (100 of 1833 non-ambiguous labels, split `train`, seed 7)

Reviewed by Claude on 2026-12-27, not by hand by the person, after the person asked the build to proceed (DECISIONS #80). Mark each label `ok` or `wrong` (and why) in the Verdict line. A label is wrong when its rating, rationale, a key risk or a cited event doesn't match what the evidence showed on that date.

## 1. scn-003 WLD-1 as of 2026-08-10 (noisy_healthy)

- Epic: Team workspaces, due 2026-09-11, 24 business days left
- **Label: green** (0.84): Lots of activity on Team workspaces, but nothing that threatens 2026-09-11: recent hiccups were fixed quickly.
- Verdict: ok

## 2. scn-003 WLD-2 as of 2026-07-27 (healthy)

- Epic: Billing portal, due 2026-08-28, 24 business days left
- **Label: green** (0.82): Billing portal is progressing steadily: 14 of 28 tickets done with 24 business days to 2026-08-28. Nothing threatens the date.
- Verdict: ok

## 3. scn-003 WLD-2 as of 2026-08-03 (healthy)

- Epic: Billing portal, due 2026-08-28, 19 business days left
- **Label: green** (0.8): Billing portal is progressing steadily: 17 of 28 tickets done with 19 business days to 2026-08-28. Nothing threatens the date.
- Verdict: ok

## 4. scn-003 WLD-4 as of 2026-06-29 (late_scare)

- Epic: Partner webhooks, due 2026-08-28, 44 business days left
- **Label: green** (0.87): Work on Partner webhooks has barely started, so there's no evidence of risk to 2026-08-28 yet.
- Verdict: ok

## 5. scn-003 WLD-5 as of 2026-06-22 (blocked_review)

- Epic: Rate limiter, due 2026-08-14, 39 business days left
- **Label: green** (0.8): Work on Rate limiter has barely started, so there's no evidence of risk to 2026-08-14 yet.
- Verdict: ok

## 6. scn-004 QSR-1 as of 2026-07-27 (quiet_drift)

- Epic: Tax calculation, due 2026-08-07, 9 business days left
- **Label: red** (0.79): At the current pace, Tax calculation is unlikely to finish its 23 open points in the 9 business days left before 2026-08-07.
- Risk: Pace is short of the plan: 9 of 18 tickets done, 23 points open
  - `evt_21400c13d9c8` 2026-07-27 15:10 #quasar-eng chidi.haddad: "Is Tax calculation (QSR-1) still looking ok for Aug 07? Feels a bit slow."
  - `evt_50984b3d7338` 2026-07-27 15:33 #quasar-eng kofi.petrov (thread reply): "Should be ok, a few things took longer than estimated."
  - `evt_9d3dcc61851c` 2026-07-06 07:32 chidi.haddad created epic QSR-1 'Tax calculation' (owner kofi.petrov, due 2026-08-07)
- Action: Re-plan the remaining work with kofi.petrov: cut scope or add capacity.
- Action: Check with kofi.petrov whether anything is slowing the work that isn't in the tracker.
- Signals: burn_gap (1); owner_overload (1)
- Verdict: ok

## 7. scn-004 QSR-1 as of 2026-08-10 (quiet_drift)

- Epic: Tax calculation, due 2026-08-17, 5 business days left
- **Label: red** (0.85): The due date has already moved from 2026-08-07 to 2026-08-17. The pace fell short of the plan without a single blocker.
- Risk: Pace is short of the plan: 13 of 18 tickets done, 11 points open
  - `evt_e79425117d9a` 2026-08-04 16:35 #quasar-eng chidi.haddad: "Re-planned Tax calculation (QSR-1): new target Aug 17."
  - `evt_a6f8e0a31f57` 2026-08-07 11:31 kofi.petrov changed status of QSR-17 'Tax-inclusive pricing': In Review -> Done
- Risk: Due date already moved from 2026-08-07 to 2026-08-17
  - `evt_cafcae9f326e` 2026-08-04 16:30 chidi.haddad changed due date of QSR-1 'Tax calculation': 2026-08-07 -> 2026-08-17
- Action: Check with kofi.petrov whether anything is slowing the work that isn't in the tracker.
- Action: Re-plan the remaining work with kofi.petrov: cut scope or add capacity.
- Signals: due_date_pushed (3); burn_gap (1)
- Verdict: ok

## 8. scn-004 QSR-2 as of 2026-07-13 (blocked_review)

- Epic: Support chat widget, due 2026-08-07, 19 business days left
- **Label: green** (0.86): No credible risk to 2026-08-07: 3 of 12 tickets are done and work is moving.
- Verdict: ok

## 9. scn-004 QSR-4 as of 2026-07-27 (owner_overload)

- Epic: Fraud scoring, due 2026-08-07, 9 business days left
- **Label: red** (0.75): zara.novak is still spread across interrupts (QSR-64, QSR-65, QSR-66) and several Fraud scoring tickets, with only 9 business days left. The 2026-08-07 date is unlikely to hold.
- Risk: zara.novak has more than three tickets in progress, including QSR-64, QSR-65, QSR-66
  - `evt_e11377183b99` 2026-07-24 10:15 #quasar-eng chidi.haddad: "Status check on Fraud scoring (QSR-4): Aug 07 is two weeks out and several tickets are still open. Where are we?"
  - `evt_a58932b79e5a` 2026-07-24 10:37 #quasar-eng zara.novak (thread reply): "Still catching up after the incident work. QSR-38 hasn't started."
  - `evt_b2bdb9ac010b` 2026-07-20 12:05 #quasar-eng zara.novak: "Got pulled into QSR-64 and QSR-65 today, so Fraud scoring (QSR-4) work will slow down a bit."
- Action: Rebalance Fraud scoring tickets to someone with capacity.
- Action: Move interrupt work away from zara.novak or pause it until the epic lands.
- Signals: burn_gap (1); owner_overload (2)
- Verdict: ok

## 10. scn-004 QSR-4 as of 2026-08-10 (owner_overload)

- Epic: Fraud scoring, due 2026-08-18, 6 business days left
- **Label: red** (0.75): The due date has already moved from 2026-08-07 to 2026-08-18. zara.novak has been spread across interrupt work (QSR-64, QSR-65, QSR-66).
- Risk: zara.novak has more than three tickets in progress, including QSR-64, QSR-65, QSR-66
  - `evt_e11377183b99` 2026-07-24 10:15 #quasar-eng chidi.haddad: "Status check on Fraud scoring (QSR-4): Aug 07 is two weeks out and several tickets are still open. Where are we?"
  - `evt_a58932b79e5a` 2026-07-24 10:37 #quasar-eng zara.novak (thread reply): "Still catching up after the incident work. QSR-38 hasn't started."
  - `evt_4b955ffb7d5c` 2026-08-05 15:05 #quasar-eng chidi.haddad: "Fraud scoring (QSR-4) moves to Aug 18: zara.novak has been covering incident follow-ups."
- Risk: Due date already moved from 2026-08-07 to 2026-08-18
  - `evt_611bc329b777` 2026-08-05 15:00 chidi.haddad changed due date of QSR-4 'Fraud scoring': 2026-08-07 -> 2026-08-18
- Action: Move interrupt work away from zara.novak or pause it until the epic lands.
- Action: Rebalance Fraud scoring tickets to someone with capacity.
- Signals: due_date_pushed (3)
- Verdict: ok

## 11. scn-005 TUN-3 as of 2026-08-17 (scope_growth)

- Epic: Support chat widget, due 2026-09-25, 29 business days left
- **Label: green** (0.84): Work on Support chat widget has barely started, so there's no evidence of risk to 2026-09-25 yet.
- Verdict: ok

## 12. scn-005 TUN-3 as of 2026-08-24 (scope_growth)

- Epic: Support chat widget, due 2026-09-25, 24 business days left
- **Label: green** (0.75): The pace signal is worth watching, but with only 2 tickets done it's too early to read the pace as a risk to 2026-09-25.
- Signals: burn_gap (3)
- Verdict: ok

## 13. scn-005 TUN-5 as of 2026-08-24 (noisy_healthy)

- Epic: Search filters, due 2026-10-02, 29 business days left
- **Label: green** (0.84): No credible risk to 2026-10-02: 6 of 18 tickets are done and work is moving.
- Verdict: ok

## 14. scn-005 TUN-5 as of 2026-09-28 (noisy_healthy)

- Epic: Search filters, due 2026-10-02, 4 business days left
- **Label: green** (0.69): Lots of activity on Search filters, but nothing that threatens 2026-10-02: recent hiccups were fixed quickly.
- Signals: blocker_language (1)
- Verdict: ok

## 15. scn-006 MER-1 as of 2026-07-27 (blocked_review)

- Epic: Access reviews, due 2026-08-07, 9 business days left
- **Label: red** (0.79): Access reviews has been stuck behind the mobile platform review of MER-10 since Jul 10, with dependent tickets idle and 9 business days to go. 2026-08-07 is unlikely to hold.
- Risk: PR fernmoss-labs/meridian-api#110 has had no review from rania.reyes since Jul 10; MER-11 and MER-12 wait on it
  - `evt_3b6ea7f4cf04` 2026-07-10 10:25 #meridian-eng hamid.halvorsen: "Blocked on the mobile platform team for MER-10: still no review on https://github.example/fernmoss-labs/meridian-api/pull/110."
  - `evt_16813324de41` 2026-07-14 15:02 #meridian-eng hamid.halvorsen (thread reply): "Still waiting on mobile platform. MER-11 and MER-12 depend on it, so we can't proceed on those until it lands."
  - `evt_b0ce9939dff0` 2026-07-15 09:48 #meridian-eng tariq.sandoval (thread reply): "Escalated to the mobile platform EM, they're heads-down on a migration freeze."
- Action: Escalate the MER-10 review with the mobile platform team's lead and agree a review date.
- Action: Tell stakeholders the 2026-08-07 date depends on the mobile platform review.
- Signals: stale_ticket (2); reopened (1); burn_gap (3); owner_overload (1); blocker_language (3)
- Verdict: ok

## 16. scn-006 MER-2 as of 2026-08-24 (due_date_churn)

- Epic: Audit logging, due 2026-08-27, 3 business days left
- **Label: red** (0.85): Audit logging was re-planned from 2026-08-07 to 2026-08-27. The work has taken longer than planned.
- Risk: Work is taking longer than planned
  - `evt_293e2cd94bed` 2026-08-10 16:00 tariq.sandoval changed due date of MER-2 'Audit logging': 2026-08-13 -> 2026-08-27
- Risk: Due date pushed 2 time(s), now 2026-08-27 (originally 2026-08-07)
  - `evt_c9ccab221920` 2026-07-23 15:30 tariq.sandoval changed due date of MER-2 'Audit logging': 2026-08-07 -> 2026-08-13
  - `evt_293e2cd94bed` 2026-08-10 16:00 tariq.sandoval changed due date of MER-2 'Audit logging': 2026-08-13 -> 2026-08-27
- Action: Ask yara.marchetti for a re-estimate of the remaining work before agreeing another date.
- Action: Confirm the new date with stakeholders and what it depends on.
- Signals: due_date_pushed (3); burn_gap (1)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the ticket that ran long and its cause, but the packet didn't show them (the cited note gave another reason, or no note was in the packet); now states only the push).

## 17. scn-006 MER-4 as of 2026-08-03 (owner_overload)

- Epic: Rate limiter, due 2026-08-07, 4 business days left
- **Label: red** (0.81): uma.velasquez is still spread across interrupts (MER-109) and several Rate limiter tickets, with only 4 business days left. The 2026-08-07 date is unlikely to hold.
- Risk: uma.velasquez has more than three tickets in progress, including MER-109
  - `evt_1569474c5548` 2026-07-20 16:28 #meridian-eng tariq.sandoval: "@uma.velasquez any relief on the interrupt load? How is Rate limiter (MER-4) doing?"
  - `evt_6e1837e5f641` 2026-07-20 16:53 #meridian-eng uma.velasquez (thread reply): "Still juggling interrupts. Making some progress on the epic, slower than planned."
  - `evt_9f29e47b5568` 2026-07-24 10:15 #meridian-eng tariq.sandoval: "Status check on Rate limiter (MER-4): Aug 07 is two weeks out and several tickets are still open. Where are we?"
- Action: Move interrupt work away from uma.velasquez or pause it until the epic lands.
- Action: Rebalance Rate limiter tickets to someone with capacity.
- Signals: stale_ticket (2)
- Verdict: ok after fix. Before the fix: wrong (rating right; it listed interrupt tickets the packet didn't show; now names only the ones it shows, or none).

## 18. scn-006 MER-5 as of 2026-07-06 (healthy)

- Epic: Team workspaces, due 2026-08-07, 24 business days left
- **Label: green** (0.79): No credible risk to 2026-08-07: 4 of 13 tickets are done and work is moving.
- Verdict: ok

## 19. scn-006 MER-7 as of 2026-06-22 (scope_growth)

- Epic: Partner webhooks, due 2026-07-31, 29 business days left
- **Label: green** (0.87): Work on Partner webhooks has barely started, so there's no evidence of risk to 2026-07-31 yet.
- Verdict: ok

## 20. scn-007 NIM-3 as of 2026-03-23 (owner_overload)

- Epic: Invoice PDFs, due 2026-03-25, 2 business days left
- **Label: red** (0.86): Invoice PDFs was re-planned from 2026-03-13 to 2026-03-25. rhea.kowalski has been covering interrupt work.
- Risk: rhea.kowalski is splitting time between interrupts and the epic
  - `evt_e8f8a43b3142` 2026-03-10 15:05 #nimbus-eng ada.zielinski: "Invoice PDFs (NIM-3) moves to Mar 25: rhea.kowalski has been covering incident follow-ups."
- Risk: Due date already moved from 2026-03-13 to 2026-03-25
  - `evt_f6b09972afbe` 2026-03-10 15:00 ada.zielinski changed due date of NIM-3 'Invoice PDFs': 2026-03-13 -> 2026-03-25
- Action: Rebalance Invoice PDFs tickets to someone with capacity.
- Action: Move interrupt work away from rhea.kowalski or pause it until the epic lands.
- Signals: due_date_pushed (3); burn_gap (2)
- Verdict: ok after fix. Before the fix: wrong (rating right; it listed interrupt tickets the packet didn't show; now names only the ones it shows, or none).

## 21. scn-008 ROK-2 as of 2026-03-23 (noisy_healthy)

- Epic: Data export API, due 2026-03-27, 4 business days left
- **Label: green** (0.66): Data export API looks busy, but the noise (quick fixes, flaky CI, design discussion) was resolved; 14 of 15 tickets are done and 2026-03-27 looks fine.
- Signals: blocker_language (1)
- Verdict: ok

## 22. scn-008 ROK-7 as of 2026-02-16 (late_scare)

- Epic: Mobile checkout, due 2026-03-20, 24 business days left
- **Label: green** (0.86): Work on Mobile checkout has barely started, so there's no evidence of risk to 2026-03-20 yet.
- Verdict: ok

## 23. scn-009 SLT-1 as of 2026-08-10 (due_date_churn)

- Epic: Inventory sync, due 2026-08-18, 6 business days left
- **Label: red** (0.81): The due date has already moved from 2026-07-31 to 2026-08-18. The work has taken longer than planned.
- Risk: Work is taking longer than planned
  - `evt_a0ae177392fa` 2026-07-30 16:05 #saltmarsh-eng greta.kowalski: "Pushing Inventory sync (SLT-1) again, now Aug 18: review feedback needs another pass."
- Risk: Due date pushed 2 time(s), now 2026-08-18 (originally 2026-07-31)
  - `evt_6305369f3150` 2026-07-16 15:30 greta.kowalski changed due date of SLT-1 'Inventory sync': 2026-07-31 -> 2026-08-06
  - `evt_8b7e0cc76598` 2026-07-30 16:00 greta.kowalski changed due date of SLT-1 'Inventory sync': 2026-08-06 -> 2026-08-18
- Action: Confirm the new date with stakeholders and what it depends on.
- Action: Ask dmitri.zielinski for a re-estimate of the remaining work before agreeing another date.
- Signals: due_date_pushed (3)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the ticket that ran long and its cause, but the packet didn't show them (the cited note gave another reason, or no note was in the packet); now states only the push).

## 24. scn-009 SLT-3 as of 2026-08-03 (blocked_review)

- Epic: Mobile checkout, due 2026-08-10, 5 business days left
- **Label: red** (0.81): Mobile checkout was re-planned from 2026-07-31 to 2026-08-10. The security team's review of SLT-66 held it up.
- Risk: SLT-66 is waiting on the security team's review
  - `evt_123be70a0096` 2026-07-28 15:35 #saltmarsh-eng greta.kowalski: "Heads up: Mobile checkout (SLT-3) won't make Jul 31. Moving the target to Aug 10 because of the security review delay."
  - `evt_0e8a106d726b` 2026-07-16 09:48 #saltmarsh-eng greta.kowalski (thread reply): "Escalated to the security EM, they're heads-down on a migration freeze."
  - `evt_3a8137ed19a8` 2026-07-20 11:14 #saltmarsh-eng bea.diallo (thread reply): "Honestly not sure. We're waiting on the security team for SLT-66, and 3 tickets are stuck behind it."
- Risk: Due date already moved from 2026-07-31 to 2026-08-10
  - `evt_247c6db8e9d5` 2026-07-28 15:30 greta.kowalski changed due date of SLT-3 'Mobile checkout': 2026-07-31 -> 2026-08-10
- Action: Ask bea.diallo which dependent work can start before SLT-66 merges.
- Action: Tell stakeholders the 2026-08-10 date depends on the security review.
- Signals: reopened (1); due_date_pushed (3); burn_gap (2); blocker_language (2)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the blocking team, ticket or start date without packet evidence for it; now names only what the packet shows).

## 25. scn-009 SLT-7 as of 2026-07-13 (quiet_drift)

- Epic: Invoice PDFs, due 2026-07-17, 4 business days left
- **Label: red** (0.8): At the current pace, Invoice PDFs is unlikely to finish its 20 open points in the 4 business days left before 2026-07-17.
- Risk: Pace is short of the plan: 13 of 20 tickets done, 20 points open
  - `evt_78a9bbc6dda4` 2026-06-15 07:42 greta.kowalski created epic SLT-7 'Invoice PDFs' (owner arjun.kamau, due 2026-07-17)
  - `evt_5f23daedc3ed` 2026-07-13 11:16 arjun.kamau changed status of SLT-104 'Line item tables': In Review -> Done
- Action: Check with arjun.kamau whether anything is slowing the work that isn't in the tracker.
- Action: Re-plan the remaining work with arjun.kamau: cut scope or add capacity.
- Signals: burn_gap (3)
- Verdict: ok

## 26. scn-010 TUN-3 as of 2026-03-30 (due_date_churn)

- Epic: Fraud scoring, due 2026-04-17, 14 business days left
- **Label: red** (0.75): The due date has already moved from 2026-04-10 to 2026-04-17. TUN-73 ran long because the data migration turned out messier than expected.
- Risk: TUN-73 is taking longer than planned: the data migration
  - `evt_a191272c7dcb` 2026-03-20 15:35 #tundra-eng jin.petrov: "Moving Fraud scoring (TUN-3) to Apr 17: the data migration needs more time."
- Risk: Due date pushed 1 time(s), now 2026-04-17 (originally 2026-04-10)
  - `evt_f11c76f42595` 2026-03-20 15:30 jin.petrov changed due date of TUN-3 'Fraud scoring': 2026-04-10 -> 2026-04-17
- Action: Confirm the new date with stakeholders and what it depends on.
- Action: Ask olu.nakamura for a re-estimate of the remaining work before agreeing another date.
- Signals: due_date_pushed (2); burn_gap (1)
- Verdict: ok

## 27. scn-011 EMB-1 as of 2026-05-04 (healthy)

- Epic: Data export API, due 2026-05-29, 19 business days left
- **Label: green** (0.71): Data export API is progressing steadily: 10 of 21 tickets done with 19 business days to 2026-05-29. Nothing threatens the date.
- Signals: burn_gap (1); owner_overload (1)
- Verdict: ok

## 28. scn-011 EMB-1 as of 2026-05-25 (healthy)

- Epic: Data export API, due 2026-05-29, 4 business days left
- **Label: green** (0.84): Data export API is progressing steadily: 18 of 21 tickets done with 4 business days to 2026-05-29. Nothing threatens the date.
- Verdict: ok

## 29. scn-011 EMB-3 as of 2026-04-27 (blocked_review)

- Epic: Feature flags service, due 2026-05-08, 9 business days left
- **Label: red** (0.76): The ledger team's review of EMB-22 has held up Feature flags service since Apr 20, and only 9 business days remain before 2026-05-08. The date is unlikely to hold without intervention.
- Risk: PR tidewater-systems/ember-api#117 has had no review from hamid.zielinski since Apr 20; EMB-25 and EMB-28 and EMB-31 wait on it
  - `evt_0df3b9c05ab9` 2026-04-17 14:12 ines.park requested review of PR tidewater-systems/ember-api#117 'Percentage rollouts' from hamid.zielinski
  - `evt_ae629a082463` 2026-04-20 10:25 #ember-eng ines.park: "Blocked on the ledger team for EMB-22: still no review on https://github.example/tidewater-systems/ember-api/pull/117."
  - `evt_c36b1bec43f3` 2026-04-22 15:02 #ember-eng ines.park (thread reply): "Still waiting on ledger. EMB-25 and EMB-28 and EMB-31 depend on it, so we can't proceed on those until it lands."
- Action: Escalate the EMB-22 review with the ledger team's lead and agree a review date.
- Action: Tell stakeholders the 2026-05-08 date depends on the ledger review.
- Signals: stale_review (2); burn_gap (1); owner_overload (1); blocker_language (3)
- Verdict: ok

## 30. scn-013 ZEP-1 as of 2026-04-06 (late_scare)

- Epic: Inventory sync, due 2026-04-10, 4 business days left
- **Label: green** (0.83): The billing team approved and merged saffron-works/zephyr-api#131, so ZEP-17 is unblocked and Inventory sync is back on pace for 2026-04-10.
- Verdict: ok

## 31. scn-013 ZEP-3 as of 2026-03-09 (noisy_healthy)

- Epic: Usage metering, due 2026-03-20, 9 business days left
- **Label: green** (0.66): Lots of activity on Usage metering, but nothing that threatens 2026-03-20: recent hiccups were fixed quickly.
- Signals: reopened (2); blocker_language (1)
- Verdict: ok

## 32. scn-013 ZEP-7 as of 2026-02-02 (due_date_churn)

- Epic: Access reviews, due 2026-03-20, 34 business days left
- **Label: green** (0.84): Work on Access reviews has barely started, so there's no evidence of risk to 2026-03-20 yet.
- Verdict: ok

## 33. scn-014 ROK-4 as of 2026-07-06 (due_date_churn)

- Epic: Loyalty points, due 2026-08-14, 29 business days left
- **Label: green** (0.76): Work on Loyalty points has barely started, so there's no evidence of risk to 2026-08-14 yet.
- Verdict: ok

## 34. scn-014 ROK-7 as of 2026-08-24 (blocked_review)

- Epic: Search filters, due 2026-08-25, 1 business days left
- **Label: red** (0.81): The due date has already moved from 2026-08-14 to 2026-08-25. It has been waiting on another team's review.
- Risk: Work is waiting on another team's review
  - `evt_3a0d31549a0a` 2026-08-11 15:35 #rookery-eng camila.bianchi: "Heads up: Search filters (ROK-7) won't make Aug 14. Moving the target to Aug 25 because of the ledger review delay."
- Risk: Due date already moved from 2026-08-14 to 2026-08-25
  - `evt_b8b6c18dc12f` 2026-08-11 15:30 camila.bianchi changed due date of ROK-7 'Search filters': 2026-08-14 -> 2026-08-25
- Action: Tell stakeholders the 2026-08-25 date depends on the ledger review.
- Signals: due_date_pushed (3); burn_gap (3)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the blocking team, ticket or start date without packet evidence for it; now names only what the packet shows).

## 35. scn-015 BOR-2 as of 2026-07-20 (due_date_churn)

- Epic: Fraud scoring, due 2026-09-04, 34 business days left
- **Label: green** (0.78): Work on Fraud scoring has barely started, so there's no evidence of risk to 2026-09-04 yet.
- Verdict: ok

## 36. scn-015 BOR-3 as of 2026-08-03 (scope_growth)

- Epic: Customer health dashboard, due 2026-09-11, 29 business days left
- **Label: green** (0.86): Work on Customer health dashboard has barely started, so there's no evidence of risk to 2026-09-11 yet.
- Verdict: ok

## 37. scn-017 SLT-4 as of 2026-06-15 (due_date_churn)

- Epic: Billing portal, due 2026-06-23, 6 business days left
- **Label: red** (0.85): Billing portal was re-planned from 2026-06-05 to 2026-06-23. The work has taken longer than planned.
- Risk: Work is taking longer than planned
  - `evt_3fc0286f5eac` 2026-06-08 16:05 #saltmarsh-eng hamid.novak: "Pushing Billing portal (SLT-4) again, now Jun 23: review feedback needs another pass."
- Risk: Due date pushed 2 time(s), now 2026-06-23 (originally 2026-06-05)
  - `evt_95f0ef4867b7` 2026-05-26 15:30 hamid.novak changed due date of SLT-4 'Billing portal': 2026-06-05 -> 2026-06-12
  - `evt_b522931bb4f5` 2026-06-08 16:00 hamid.novak changed due date of SLT-4 'Billing portal': 2026-06-12 -> 2026-06-23
- Action: Confirm the new date with stakeholders and what it depends on.
- Action: Ask valentina.sorensen for a re-estimate of the remaining work before agreeing another date.
- Signals: due_date_pushed (3)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the ticket that ran long and its cause, but the packet didn't show them (the cited note gave another reason, or no note was in the packet); now states only the push).

## 38. scn-018 QSR-3 as of 2026-06-29 (late_scare)

- Epic: Mobile checkout, due 2026-08-28, 44 business days left
- **Label: green** (0.86): Work on Mobile checkout has barely started, so there's no evidence of risk to 2026-08-28 yet.
- Verdict: ok

## 39. scn-018 QSR-3 as of 2026-08-24 (late_scare)

- Epic: Mobile checkout, due 2026-08-28, 4 business days left
- **Label: green** (0.84): The data platform team approved and merged brackenridge-software/quasar-api#122, so QSR-61 is unblocked and Mobile checkout is back on pace for 2026-08-28.
- Verdict: ok

## 40. scn-018 QSR-4 as of 2026-08-17 (owner_overload)

- Epic: Billing portal, due 2026-08-20, 3 business days left
- **Label: red** (0.87): Billing portal was re-planned from 2026-08-07 to 2026-08-20. zeynep.park has been spread across interrupt work (QSR-76, QSR-77, QSR-78).
- Risk: zeynep.park has more than three tickets in progress, including QSR-76, QSR-77, QSR-78
  - `evt_d8ac2201eac2` 2026-07-28 10:15 #quasar-eng mateo.halvorsen: "Status check on Billing portal (QSR-4): Aug 07 is two weeks out and several tickets are still open. Where are we?"
  - `evt_6b23138c522d` 2026-07-28 10:19 #quasar-eng zeynep.park (thread reply): "Still catching up after the incident work. QSR-75 hasn't started."
  - `evt_bcd57c796189` 2026-08-03 15:05 #quasar-eng mateo.halvorsen: "Billing portal (QSR-4) moves to Aug 20: zeynep.park has been covering incident follow-ups."
- Risk: Due date already moved from 2026-08-07 to 2026-08-20
  - `evt_d3ed488f59a6` 2026-08-03 15:00 mateo.halvorsen changed due date of QSR-4 'Billing portal': 2026-08-07 -> 2026-08-20
- Action: Move interrupt work away from zeynep.park or pause it until the epic lands.
- Action: Rebalance Billing portal tickets to someone with capacity.
- Signals: due_date_pushed (3); burn_gap (1)
- Verdict: ok

## 41. scn-019 CIN-3 as of 2026-04-20 (blocked_review)

- Epic: Billing portal, due 2026-04-29, 7 business days left
- **Label: red** (0.76): Billing portal was re-planned from 2026-04-17 to 2026-04-29. The identity team's review of CIN-27 held it up.
- Risk: CIN-27 is waiting on the identity team's review
  - `evt_ee087bb970be` 2026-04-14 15:35 #cinder-eng rhea.park: "Heads up: Billing portal (CIN-3) won't make Apr 17. Moving the target to Apr 29 because of the identity review delay."
  - `evt_5ca5df8531f7` 2026-04-03 15:02 #cinder-eng leila.banerjee (thread reply): "Still waiting on identity. CIN-31 and CIN-35 and CIN-39 depend on it, so we can't proceed on those until it lands."
  - `evt_6a143aaac657` 2026-04-06 09:48 #cinder-eng rhea.park (thread reply): "Escalated to the identity EM, they're heads-down on a migration freeze."
- Risk: Due date already moved from 2026-04-17 to 2026-04-29
  - `evt_14d4095bfb43` 2026-04-14 15:30 rhea.park changed due date of CIN-3 'Billing portal': 2026-04-17 -> 2026-04-29
- Action: Escalate the CIN-27 review with the identity team's lead and agree a review date.
- Action: Tell stakeholders the 2026-04-29 date depends on the identity review.
- Signals: stale_ticket (2); reopened (1); due_date_pushed (3); burn_gap (2); blocker_language (3)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the blocking team, ticket or start date without packet evidence for it; now names only what the packet shows).

## 42. scn-020 DRF-3 as of 2026-04-06 (quiet_drift)

- Epic: Partner webhooks, due 2026-04-24, 14 business days left
- **Label: amber** (0.62): No explicit blockers, but the pace on Partner webhooks (13 of 24 tickets done, 28 points open) suggests 2026-04-24 is at risk.
- Risk: Pace is short of the plan: 13 of 24 tickets done, 28 points open
  - `evt_dda7079151bd` 2026-03-13 15:10 #driftwood-eng marta.tran: "Is Partner webhooks (DRF-3) still looking ok for Apr 24? Feels a bit slow."
  - `evt_a213cc1380d4` 2026-03-13 15:17 #driftwood-eng bilal.abara (thread reply): "Should be ok, a few things took longer than estimated."
  - `evt_932a2e971ecb` 2026-02-23 07:36 marta.tran created epic DRF-3 'Partner webhooks' (owner bilal.abara, due 2026-04-24)
- Action: Re-plan the remaining work with bilal.abara: cut scope or add capacity.
- Action: Check with bilal.abara whether anything is slowing the work that isn't in the tracker.
- Signals: burn_gap (2)
- Verdict: ok

## 43. scn-020 DRF-5 as of 2026-02-23 (healthy)

- Epic: SSO integration, due 2026-05-01, 49 business days left
- **Label: green** (0.81): Work on SSO integration has barely started, so there's no evidence of risk to 2026-05-01 yet.
- Verdict: ok

## 44. scn-021 WLD-2 as of 2026-09-14 (late_scare)

- Epic: Customer health dashboard, due 2026-09-18, 4 business days left
- **Label: green** (0.77): The data platform team approved and merged saffron-works/wildfern-api#119, so WLD-53 is unblocked and Customer health dashboard is back on pace for 2026-09-18.
- Signals: burn_gap (2); blocker_language (2)
- Verdict: ok

## 45. scn-022 BOR-2 as of 2026-07-13 (quiet_drift)

- Epic: SSO integration, due 2026-08-21, 29 business days left
- **Label: green** (0.85): Work on SSO integration has barely started, so there's no evidence of risk to 2026-08-21 yet.
- Verdict: ok

## 46. scn-023 GRN-1 as of 2026-06-01 (scope_growth)

- Epic: Support chat widget, due 2026-06-19, 14 business days left
- **Label: amber** (0.63): Scope grew by about 33% mid-flight (GRN-127, GRN-128, GRN-129, GRN-130, GRN-131, GRN-132). The original plan for 2026-06-19 likely can't absorb it without a trade-off.
- Risk: 6 tickets added after the start (+33%): GRN-127, GRN-128, GRN-129, GRN-130, GRN-131, GRN-132
  - `evt_6795f2d46dc3` 2026-05-15 11:10 greta.park created GRN-127 'Support chat widget: rollout plan' under GRN-1 (3 pts, assignee greta.park)
  - `evt_08beeecf4e3a` 2026-05-15 11:12 leila.diallo created GRN-128 'Support chat widget: edge case fixes' under GRN-1 (3 pts, assignee leila.diallo)
  - `evt_f445dc9d0b98` 2026-05-15 11:14 greta.park created GRN-129 'Support chat widget: admin tooling' under GRN-1 (3 pts, assignee greta.park)
- Action: Review the added scope with product: cut, defer, or move the date explicitly.
- Action: Re-plan the remaining work against 2026-06-19 with the added tickets included.
- Signals: scope_growth (2); burn_gap (2)
- Verdict: ok

## 47. scn-023 GRN-5 as of 2026-05-11 (owner_overload)

- Epic: Customer health dashboard, due 2026-06-19, 29 business days left
- **Label: green** (0.82): No credible risk to 2026-06-19: 7 of 21 tickets are done and work is moving.
- Verdict: ok

## 48. scn-023 GRN-5 as of 2026-06-15 (owner_overload)

- Epic: Customer health dashboard, due 2026-07-03, 14 business days left
- **Label: red** (0.79): The due date has already moved from 2026-06-19 to 2026-07-03. yara.banerjee has been covering interrupt work.
- Risk: yara.banerjee is splitting time between interrupts and the epic
  - `evt_ae54d079455a` 2026-06-09 10:15 #granite-eng mateo.nakamura: "Status check on Customer health dashboard (GRN-5): Jun 19 is two weeks out and several tickets are still open. Where are we?"
  - `evt_9739f2aefe41` 2026-06-09 10:33 #granite-eng yara.banerjee (thread reply): "Still catching up after the incident work. GRN-119 hasn't started."
  - `evt_f18f670d65e2` 2026-06-15 15:05 #granite-eng mateo.nakamura: "Customer health dashboard (GRN-5) moves to Jul 03: yara.banerjee has been covering incident follow-ups."
- Risk: Due date already moved from 2026-06-19 to 2026-07-03
  - `evt_0cb366825e57` 2026-06-15 15:00 mateo.nakamura changed due date of GRN-5 'Customer health dashboard': 2026-06-19 -> 2026-07-03
- Action: Rebalance Customer health dashboard tickets to someone with capacity.
- Action: Move interrupt work away from yara.banerjee or pause it until the epic lands.
- Signals: due_date_pushed (3); owner_overload (1)
- Verdict: ok after fix. Before the fix: wrong (rating right; it listed interrupt tickets the packet didn't show; now names only the ones it shows, or none).

## 49. scn-024 FJD-2 as of 2026-07-20 (healthy)

- Epic: Image pipeline, due 2026-07-24, 4 business days left
- **Label: green** (0.81): Image pipeline is progressing steadily: 14 of 15 tickets done with 4 business days to 2026-07-24. Nothing threatens the date.
- Verdict: ok

## 50. scn-025 HAL-3 as of 2026-02-09 (blocked_review)

- Epic: Support chat widget, due 2026-03-27, 34 business days left
- **Label: green** (0.84): Work on Support chat widget has barely started, so there's no evidence of risk to 2026-03-27 yet.
- Verdict: ok

## 51. scn-026 NIM-1 as of 2026-04-27 (due_date_churn)

- Epic: Data export API, due 2026-06-05, 29 business days left
- **Label: green** (0.81): Work on Data export API has barely started, so there's no evidence of risk to 2026-06-05 yet.
- Verdict: ok

## 52. scn-026 NIM-1 as of 2026-06-08 (due_date_churn)

- Epic: Data export API, due 2026-06-24, 12 business days left
- **Label: red** (0.79): Data export API was re-planned from 2026-06-05 to 2026-06-24. The work has taken longer than planned.
- Risk: Work is taking longer than planned
  - `evt_52a5c54c7657` 2026-06-05 16:05 #nimbus-eng zeynep.yilmaz: "Pushing Data export API (NIM-1) again, now Jun 24: review feedback needs another pass."
- Risk: Due date pushed 2 time(s), now 2026-06-24 (originally 2026-06-05)
  - `evt_83dddb3057b9` 2026-05-20 15:30 zeynep.yilmaz changed due date of NIM-1 'Data export API': 2026-06-05 -> 2026-06-11
  - `evt_555fb1e2858a` 2026-06-05 16:00 zeynep.yilmaz changed due date of NIM-1 'Data export API': 2026-06-11 -> 2026-06-24
- Action: Confirm the new date with stakeholders and what it depends on.
- Action: Ask sefa.bianchi for a re-estimate of the remaining work before agreeing another date.
- Signals: due_date_pushed (3)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the ticket that ran long and its cause, but the packet didn't show them (the cited note gave another reason, or no note was in the packet); now states only the push).

## 53. scn-026 NIM-3 as of 2026-05-04 (late_scare)

- Epic: Fraud scoring, due 2026-06-19, 34 business days left
- **Label: green** (0.8): Fraud scoring is progressing steadily: 6 of 26 tickets done with 34 business days to 2026-06-19. Nothing threatens the date.
- Verdict: ok

## 54. scn-026 NIM-4 as of 2026-04-20 (owner_overload)

- Epic: Feature flags service, due 2026-05-22, 24 business days left
- **Label: green** (0.73): Feature flags service is progressing steadily: 3 of 14 tickets done with 24 business days to 2026-05-22. Nothing threatens the date.
- Signals: burn_gap (1)
- Verdict: ok

## 55. scn-026 NIM-4 as of 2026-05-18 (owner_overload)

- Epic: Feature flags service, due 2026-05-22, 4 business days left
- **Label: red** (0.82): kofi.andersen is still spread across interrupts (NIM-93) and several Feature flags service tickets, with only 4 business days left. The 2026-05-22 date is unlikely to hold.
- Risk: kofi.andersen has more than three tickets in progress, including NIM-93
  - `evt_41ae67f17217` 2026-05-06 16:38 #nimbus-eng zeynep.yilmaz: "@kofi.andersen any relief on the interrupt load? How is Feature flags service (NIM-4) doing?"
  - `evt_11bfc3927c92` 2026-05-06 16:51 #nimbus-eng kofi.andersen (thread reply): "Not really, NIM-93 is still on me. The epic is moving slowly."
  - `evt_ddb442e32bb3` 2026-05-11 10:15 #nimbus-eng zeynep.yilmaz: "Status check on Feature flags service (NIM-4): May 22 is two weeks out and several tickets are still open. Where are we?"
- Action: Rebalance Feature flags service tickets to someone with capacity.
- Action: Move interrupt work away from kofi.andersen or pause it until the epic lands.
- Signals: burn_gap (2)
- Verdict: ok after fix. Before the fix: wrong (rating right; it listed interrupt tickets the packet didn't show; now names only the ones it shows, or none).

## 56. scn-027 UMB-3 as of 2026-07-27 (quiet_drift)

- Epic: Image pipeline, due 2026-08-28, 24 business days left
- **Label: green** (0.86): Work on Image pipeline has barely started, so there's no evidence of risk to 2026-08-28 yet.
- Verdict: ok

## 57. scn-028 NIM-3 as of 2026-03-16 (due_date_churn)

- Epic: Billing portal, due 2026-04-24, 29 business days left
- **Label: green** (0.78): Work on Billing portal has barely started, so there's no evidence of risk to 2026-04-24 yet.
- Verdict: ok

## 58. scn-028 NIM-4 as of 2026-04-13 (quiet_drift)

- Epic: Partner webhooks, due 2026-04-24, 9 business days left
- **Label: red** (0.83): At the current pace, Partner webhooks is unlikely to finish its 30 open points in the 9 business days left before 2026-04-24.
- Risk: Pace is short of the plan: 9 of 18 tickets done, 30 points open
  - `evt_a085ac3b2d54` 2026-03-16 07:38 yusuf.haddad created epic NIM-4 'Partner webhooks' (owner fiona.eriksen, due 2026-04-24)
  - `evt_936cb41432f7` 2026-04-13 10:55 fiona.eriksen changed status of NIM-61 'Webhook docs': In Review -> Done
- Action: Re-plan the remaining work with fiona.eriksen: cut scope or add capacity.
- Action: Check with fiona.eriksen whether anything is slowing the work that isn't in the tracker.
- Signals: burn_gap (2)
- Verdict: ok

## 59. scn-029 FJD-3 as of 2026-04-06 (noisy_healthy)

- Epic: Inventory sync, due 2026-05-08, 24 business days left
- **Label: green** (0.76): Inventory sync is progressing steadily: 3 of 20 tickets done with 24 business days to 2026-05-08. Nothing threatens the date.
- Verdict: ok

## 60. scn-030 SLT-3 as of 2026-04-06 (healthy)

- Epic: Feature flags service, due 2026-04-10, 4 business days left
- **Label: green** (0.66): Feature flags service shows a pace signal, which is worth a look, but nothing in the evidence points to a risk to 2026-04-10 yet.
- Signals: burn_gap (2)
- Verdict: ok

## 61. scn-031 DRF-1 as of 2026-09-14 (healthy)

- Epic: Calendar sync, due 2026-09-25, 9 business days left
- **Label: green** (0.78): Calendar sync is progressing steadily: 22 of 27 tickets done with 9 business days to 2026-09-25. Nothing threatens the date.
- Verdict: ok

## 62. scn-031 DRF-3 as of 2026-08-03 (quiet_drift)

- Epic: Image pipeline, due 2026-09-04, 24 business days left
- **Label: green** (0.8): Work on Image pipeline has barely started, so there's no evidence of risk to 2026-09-04 yet.
- Verdict: ok

## 63. scn-031 DRF-7 as of 2026-07-27 (due_date_churn)

- Epic: Inventory sync, due 2026-08-28, 24 business days left
- **Label: green** (0.76): The pace signal is worth watching, but with only 2 tickets done it's too early to read the pace as a risk to 2026-08-28.
- Signals: burn_gap (3)
- Verdict: ok

## 64. scn-032 KES-1 as of 2026-03-02 (late_scare)

- Epic: Partner webhooks, due 2026-04-03, 24 business days left
- **Label: green** (0.79): Work on Partner webhooks has barely started, so there's no evidence of risk to 2026-04-03 yet.
- Verdict: ok

## 65. scn-033 GRN-2 as of 2026-03-16 (due_date_churn)

- Epic: Rate limiter, due 2026-04-24, 29 business days left
- **Label: green** (0.76): Work on Rate limiter has barely started, so there's no evidence of risk to 2026-04-24 yet.
- Verdict: ok

## 66. scn-033 GRN-2 as of 2026-04-20 (due_date_churn)

- Epic: Rate limiter, due 2026-04-30, 8 business days left
- **Label: red** (0.84): The due date has already moved from 2026-04-24 to 2026-04-30. More time was needed for the data migration.
- Risk: Work is taking longer than planned
  - `evt_fd033983b463` 2026-04-08 15:35 #granite-eng elif.takahashi: "Moving Rate limiter (GRN-2) to Apr 30: the data migration needs more time."
- Risk: Due date pushed 1 time(s), now 2026-04-30 (originally 2026-04-24)
  - `evt_8c2977dd5c3c` 2026-04-08 15:30 elif.takahashi changed due date of GRN-2 'Rate limiter': 2026-04-24 -> 2026-04-30
- Action: Ask anders.nakamura for a re-estimate of the remaining work before agreeing another date.
- Action: Confirm the new date with stakeholders and what it depends on.
- Signals: due_date_pushed (2); burn_gap (1)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the ticket that ran long and its cause, but the packet didn't show them (the cited note gave another reason, or no note was in the packet); now states only the push).

## 67. scn-033 GRN-3 as of 2026-05-11 (quiet_drift)

- Epic: Fraud scoring, due 2026-05-13, 2 business days left
- **Label: red** (0.86): The due date has already moved from 2026-05-01 to 2026-05-13. The pace fell short of the plan without a single blocker.
- Risk: Pace is short of the plan: 16 of 18 tickets done, 5 points open
  - `evt_dd7cd97b802a` 2026-04-29 16:35 #granite-eng elif.takahashi: "Re-planned Fraud scoring (GRN-3): new target May 13."
  - `evt_98988a09be51` 2026-05-06 15:48 uma.obi changed status of GRN-72 'Velocity checks': In Review -> Done
  - `evt_b39be6a3bd2a` 2026-05-08 16:20 uma.obi changed status of GRN-75 'Fraud alerts': In Progress -> Done
- Risk: Due date already moved from 2026-05-01 to 2026-05-13
  - `evt_ce194a1c4fad` 2026-04-29 16:30 elif.takahashi changed due date of GRN-3 'Fraud scoring': 2026-05-01 -> 2026-05-13
- Action: Check with uma.obi whether anything is slowing the work that isn't in the tracker.
- Action: Re-plan the remaining work with uma.obi: cut scope or add capacity.
- Signals: due_date_pushed (3); burn_gap (1)
- Verdict: ok

## 68. scn-034 HAL-3 as of 2026-03-09 (late_scare)

- Epic: Loyalty points, due 2026-04-24, 34 business days left
- **Label: green** (0.8): Work on Loyalty points has barely started, so there's no evidence of risk to 2026-04-24 yet.
- Verdict: ok

## 69. scn-034 HAL-4 as of 2026-04-13 (due_date_churn)

- Epic: Image pipeline, due 2026-04-22, 7 business days left
- **Label: red** (0.8): The due date has already moved from 2026-04-10 to 2026-04-22. The work has taken longer than planned.
- Risk: Work is taking longer than planned
  - `evt_afd7fa1560a8` 2026-04-10 16:05 #halcyon-eng paulo.nakamura: "Pushing Image pipeline (HAL-4) again, now Apr 22: QA found more issues than expected."
- Risk: Due date pushed 2 time(s), now 2026-04-22 (originally 2026-04-10)
  - `evt_a4fc88ebe203` 2026-03-25 15:30 paulo.nakamura changed due date of HAL-4 'Image pipeline': 2026-04-10 -> 2026-04-17
  - `evt_43d37653e48d` 2026-04-10 16:00 paulo.nakamura changed due date of HAL-4 'Image pipeline': 2026-04-17 -> 2026-04-22
- Action: Ask rhea.quintero for a re-estimate of the remaining work before agreeing another date.
- Action: Confirm the new date with stakeholders and what it depends on.
- Signals: due_date_pushed (3); burn_gap (1)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the ticket that ran long and its cause, but the packet didn't show them (the cited note gave another reason, or no note was in the packet); now states only the push).

## 70. scn-035 LAN-1 as of 2026-06-01 (late_scare)

- Epic: Mobile checkout, due 2026-07-03, 24 business days left
- **Label: green** (0.88): Mobile checkout is progressing steadily: 2 of 13 tickets done with 24 business days to 2026-07-03. Nothing threatens the date.
- Verdict: ok

## 71. scn-035 LAN-3 as of 2026-07-06 (owner_overload)

- Epic: Tax calculation, due 2026-07-10, 4 business days left
- **Label: red** (0.77): The due date has already moved from 2026-06-26 to 2026-07-10. valentina.brandt has been covering interrupt work.
- Risk: valentina.brandt is splitting time between interrupts and the epic
  - `evt_a1ea70cbc2cd` 2026-06-23 15:05 #lantern-eng yara.okafor: "Tax calculation (LAN-3) moves to Jul 10: valentina.brandt has been covering incident follow-ups."
- Risk: Due date already moved from 2026-06-26 to 2026-07-10
  - `evt_42c2ce6758a9` 2026-06-23 15:00 yara.okafor changed due date of LAN-3 'Tax calculation': 2026-06-26 -> 2026-07-10
- Action: Rebalance Tax calculation tickets to someone with capacity.
- Action: Move interrupt work away from valentina.brandt or pause it until the epic lands.
- Signals: due_date_pushed (3)
- Verdict: ok after fix. Before the fix: wrong (rating right; it listed interrupt tickets the packet didn't show; now names only the ones it shows, or none).

## 72. scn-036 HAL-2 as of 2026-02-23 (noisy_healthy)

- Epic: Billing portal, due 2026-04-17, 39 business days left
- **Label: green** (0.87): Billing portal is progressing steadily: 3 of 24 tickets done with 39 business days to 2026-04-17. Nothing threatens the date.
- Verdict: ok

## 73. scn-036 HAL-2 as of 2026-03-09 (noisy_healthy)

- Epic: Billing portal, due 2026-04-17, 29 business days left
- **Label: green** (0.68): Billing portal looks busy, but the noise (quick fixes, flaky CI, design discussion) was resolved; 9 of 24 tickets are done and 2026-04-17 looks fine.
- Signals: ci_flaky (1)
- Verdict: ok

## 74. scn-036 HAL-2 as of 2026-03-16 (noisy_healthy)

- Epic: Billing portal, due 2026-04-17, 24 business days left
- **Label: green** (0.68): Lots of activity on Billing portal, but nothing that threatens 2026-04-17: recent hiccups were fixed quickly.
- Signals: reopened (2); ci_flaky (1)
- Verdict: ok

## 75. scn-036 HAL-2 as of 2026-04-06 (noisy_healthy)

- Epic: Billing portal, due 2026-04-17, 9 business days left
- **Label: green** (0.69): Billing portal looks busy, but the noise (quick fixes, flaky CI, design discussion) was resolved; 19 of 24 tickets are done and 2026-04-17 looks fine.
- Signals: burn_gap (1); blocker_language (1)
- Verdict: ok

## 76. scn-037 MER-1 as of 2026-01-05 (noisy_healthy)

- Epic: Data export API, due 2026-02-27, 39 business days left
- **Label: green** (0.81): Work on Data export API has barely started, so there's no evidence of risk to 2026-02-27 yet.
- Verdict: ok

## 77. scn-037 MER-1 as of 2026-01-12 (noisy_healthy)

- Epic: Data export API, due 2026-02-27, 34 business days left
- **Label: green** (0.86): No credible risk to 2026-02-27: 3 of 24 tickets are done and work is moving.
- Verdict: ok

## 78. scn-037 MER-2 as of 2026-02-02 (scope_growth)

- Epic: Search filters, due 2026-02-06, 4 business days left
- **Label: red** (0.79): Search filters grew by about 38% mid-flight (MER-85, MER-86, MER-87, MER-88, MER-89) and has 4 business days left before 2026-02-06. The date is unlikely to hold.
- Risk: 5 tickets added after the start (+38%): MER-85, MER-86, MER-87, MER-88, MER-89
  - `evt_58f07272cf9a` 2026-01-27 15:30 #meridian-eng camila.park: "Also adding MER-89, product asked for it as a late add."
  - `evt_2c75a0db8bb2` 2026-01-29 14:00 #meridian-eng camila.park: "Search filters (MER-2) is tracking about 1 week behind with the added scope."
  - `evt_9d020c16767b` 2026-01-20 11:10 camila.park created MER-85 'Search filters: rollout plan' under MER-2 (2 pts, assignee camila.park)
- Action: Re-plan the remaining work against 2026-02-06 with the added tickets included.
- Action: Review the added scope with product: cut, defer, or move the date explicitly.
- Signals: scope_growth (2); burn_gap (3)
- Verdict: ok after fix. Before the fix: wrong (rating right; it undercounted the added scope: left out the later late-add tickets already in the packet; now counts every added ticket).

## 79. scn-037 MER-4 as of 2026-02-02 (healthy)

- Epic: Invoice PDFs, due 2026-02-20, 14 business days left
- **Label: green** (0.77): Invoice PDFs is progressing steadily: 5 of 12 tickets done with 14 business days to 2026-02-20. Nothing threatens the date.
- Verdict: ok

## 80. scn-037 MER-5 as of 2026-02-09 (due_date_churn)

- Epic: Mobile checkout, due 2026-02-25, 12 business days left
- **Label: red** (0.78): The due date has already moved from 2026-02-06 to 2026-02-25. MER-84 ran long because the legacy code path turned out messier than expected.
- Risk: MER-84 is taking longer than planned: the legacy code path
  - `evt_dc8d5f511d7e` 2026-01-27 15:35 #meridian-eng rania.marchetti: "Moving Mobile checkout (MER-5) to Feb 12: the legacy code path needs more time."
  - `evt_653f1f75af21` 2026-02-09 16:05 #meridian-eng rania.marchetti: "Pushing Mobile checkout (MER-5) again, now Feb 25: a dependency upgrade broke the build."
  - `evt_5f772d772eaa` 2026-01-20 11:10 #meridian-eng emeka.jovanovic: "MER-84 is taking longer than planned: the legacy code path turned out messier than expected."
- Risk: Due date pushed 2 time(s), now 2026-02-25 (originally 2026-02-06)
  - `evt_b7a59699ab7d` 2026-01-27 15:30 rania.marchetti changed due date of MER-5 'Mobile checkout': 2026-02-06 -> 2026-02-12
  - `evt_0809f7d7d37c` 2026-02-09 16:00 rania.marchetti changed due date of MER-5 'Mobile checkout': 2026-02-12 -> 2026-02-25
- Action: Ask emeka.jovanovic for a re-estimate of the remaining work before agreeing another date.
- Action: Confirm the new date with stakeholders and what it depends on.
- Signals: due_date_pushed (3)
- Verdict: ok

## 81. scn-039 MER-2 as of 2026-05-18 (noisy_healthy)

- Epic: Audit logging, due 2026-06-12, 19 business days left
- **Label: green** (0.66): Audit logging is progressing steadily: 2 of 8 tickets done with 19 business days to 2026-06-12. Nothing threatens the date.
- Signals: burn_gap (1)
- Verdict: ok

## 82. scn-040 YAR-4 as of 2026-08-03 (noisy_healthy)

- Epic: Partner webhooks, due 2026-09-04, 24 business days left
- **Label: green** (0.87): Work on Partner webhooks has barely started, so there's no evidence of risk to 2026-09-04 yet.
- Verdict: ok

## 83. scn-040 YAR-4 as of 2026-08-31 (noisy_healthy)

- Epic: Partner webhooks, due 2026-09-04, 4 business days left
- **Label: green** (0.7): Lots of activity on Partner webhooks, but nothing that threatens 2026-09-04: recent hiccups were fixed quickly.
- Signals: reopened (2); burn_gap (1); blocker_language (1)
- Verdict: ok

## 84. scn-040 YAR-7 as of 2026-09-07 (healthy)

- Epic: Access reviews, due 2026-09-11, 4 business days left
- **Label: green** (0.83): No credible risk to 2026-09-11: 12 of 14 tickets are done and work is moving.
- Verdict: ok

## 85. scn-041 MER-3 as of 2026-06-22 (due_date_churn)

- Epic: Fraud scoring, due 2026-06-29, 5 business days left
- **Label: red** (0.78): Fraud scoring was re-planned from 2026-06-19 to 2026-06-29. MER-37 ran long because the third-party integration turned out messier than expected.
- Risk: MER-37 is taking longer than planned: the third-party integration
  - `evt_b45bdad6afb4` 2026-06-10 15:35 #meridian-eng hamid.tran: "Moving Fraud scoring (MER-3) to Jun 29: the third-party integration needs more time."
  - `evt_a2b02b14b014` 2026-06-04 11:13 #meridian-eng thandi.ito: "MER-37 is taking longer than planned: the third-party integration turned out messier than expected."
  - `evt_c0f4b9d1c431` 2026-06-04 11:41 #meridian-eng thandi.ito (thread reply): "Probably a few days. I'll know more by the end of the week."
- Risk: Due date pushed 1 time(s), now 2026-06-29 (originally 2026-06-19)
  - `evt_5872d12dee7d` 2026-06-10 15:30 hamid.tran changed due date of MER-3 'Fraud scoring': 2026-06-19 -> 2026-06-29
- Action: Confirm the new date with stakeholders and what it depends on.
- Action: Ask thandi.ito for a re-estimate of the remaining work before agreeing another date.
- Signals: due_date_pushed (3); burn_gap (2)
- Verdict: ok

## 86. scn-042 HAL-5 as of 2026-08-31 (healthy)

- Epic: Shipping labels, due 2026-09-18, 14 business days left
- **Label: green** (0.68): Shipping labels is progressing steadily: 4 of 11 tickets done with 14 business days to 2026-09-18. Nothing threatens the date.
- Signals: burn_gap (1)
- Verdict: ok

## 87. scn-044 SLT-3 as of 2026-06-29 (scope_growth)

- Epic: Usage metering, due 2026-06-30, 1 business days left
- **Label: red** (0.82): Usage metering was re-planned from 2026-06-19 to 2026-06-30. About 43% more scope (SLT-87, SLT-88, SLT-89, SLT-90, SLT-91, SLT-92) was added after work started.
- Risk: 6 tickets added after the start (+43%): SLT-87, SLT-88, SLT-89, SLT-90, SLT-91, SLT-92
  - `evt_5c09d46e06f4` 2026-06-02 11:10 emeka.eriksen created SLT-87 'Usage metering: QA sign-off' under SLT-3 (5 pts, assignee emeka.eriksen)
  - `evt_7d749c314c45` 2026-06-02 11:12 zeynep.park created SLT-88 'Usage metering: integration tests' under SLT-3 (5 pts, assignee zeynep.park)
  - `evt_bbade9ed78b2` 2026-06-02 11:14 emeka.eriksen created SLT-89 'Usage metering: edge case fixes' under SLT-3 (3 pts, assignee emeka.eriksen)
- Risk: Due date already moved from 2026-06-19 to 2026-06-30
  - `evt_9f64739cb91a` 2026-06-16 11:00 sana.halvorsen changed due date of SLT-3 'Usage metering': 2026-06-19 -> 2026-06-30
- Action: Re-plan the remaining work against 2026-06-30 with the added tickets included.
- Action: Review the added scope with product: cut, defer, or move the date explicitly.
- Signals: due_date_pushed (3); scope_growth (2)
- Verdict: ok after fix. Before the fix: wrong (rating right; it undercounted the added scope: left out the later late-add tickets already in the packet; now counts every added ticket).

## 88. scn-044 SLT-5 as of 2026-06-22 (quiet_drift)

- Epic: Feature flags service, due 2026-07-03, 9 business days left
- **Label: red** (0.76): At the current pace, Feature flags service is unlikely to finish its 32 open points in the 9 business days left before 2026-07-03.
- Risk: Pace is short of the plan: 8 of 19 tickets done, 32 points open
  - `evt_f6544c99371a` 2026-06-19 15:10 #saltmarsh-eng sana.halvorsen: "Is Feature flags service (SLT-5) still looking ok for Jul 03? Feels a bit slow."
  - `evt_a395d99efc3e` 2026-06-19 15:32 #saltmarsh-eng zeynep.park (thread reply): "Should be ok, a few things took longer than estimated."
  - `evt_60f0bae41a39` 2026-05-18 07:40 sana.halvorsen created epic SLT-5 'Feature flags service' (owner zeynep.park, due 2026-07-03)
- Action: Re-plan the remaining work with zeynep.park: cut scope or add capacity.
- Action: Check with zeynep.park whether anything is slowing the work that isn't in the tracker.
- Signals: burn_gap (2)
- Verdict: ok

## 89. scn-045 YAR-1 as of 2026-04-27 (due_date_churn)

- Epic: Tax calculation, due 2026-05-01, 4 business days left
- **Label: red** (0.75): Tax calculation was re-planned from 2026-04-17 to 2026-05-01. The work has taken longer than planned.
- Risk: Work is taking longer than planned
  - `evt_3f03d97814b2` 2026-04-20 16:05 #yarrow-eng farid.reyes: "Pushing Tax calculation (YAR-1) again, now May 01: QA found more issues than expected."
- Risk: Due date pushed 2 time(s), now 2026-05-01 (originally 2026-04-17)
  - `evt_4f5e2886b4f6` 2026-04-07 15:30 farid.reyes changed due date of YAR-1 'Tax calculation': 2026-04-17 -> 2026-04-27
  - `evt_afd8a52ba767` 2026-04-20 16:00 farid.reyes changed due date of YAR-1 'Tax calculation': 2026-04-27 -> 2026-05-01
- Action: Ask mateo.kamau for a re-estimate of the remaining work before agreeing another date.
- Action: Confirm the new date with stakeholders and what it depends on.
- Signals: due_date_pushed (3)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the ticket that ran long and its cause, but the packet didn't show them (the cited note gave another reason, or no note was in the packet); now states only the push).

## 90. scn-046 NIM-2 as of 2026-07-06 (scope_growth)

- Epic: Tax calculation, due 2026-07-24, 14 business days left
- **Label: red** (0.78): Tax calculation was re-planned from 2026-06-26 to 2026-07-24. About 56% more scope (NIM-53, NIM-54, NIM-55, NIM-56, NIM-57) was added after work started.
- Risk: 5 tickets added after the start (+56%): NIM-53, NIM-54, NIM-55, NIM-56, NIM-57
  - `evt_cf361cd42444` 2026-06-15 15:30 #nimbus-eng ada.kaur: "Also adding NIM-56 and NIM-57, product asked for it as a late add."
  - `evt_7a1938988b9e` 2026-06-24 11:05 #nimbus-eng jin.nakamura: "Moving Tax calculation (NIM-2) target to Jul 24 to absorb the extra scope."
  - `evt_f235dd611406` 2026-06-18 14:00 #nimbus-eng ada.kaur: "Tax calculation (NIM-2) is tracking about 4 weeks behind with the added scope."
- Risk: Due date already moved from 2026-06-26 to 2026-07-24
  - `evt_aaca829850e4` 2026-06-24 11:00 jin.nakamura changed due date of NIM-2 'Tax calculation': 2026-06-26 -> 2026-07-24
- Action: Re-plan the remaining work against 2026-07-24 with the added tickets included.
- Action: Review the added scope with product: cut, defer, or move the date explicitly.
- Signals: due_date_pushed (3); scope_growth (3); burn_gap (1)
- Verdict: ok after fix. Before the fix: wrong (rating right; it undercounted the added scope: left out the later late-add tickets already in the packet; now counts every added ticket).

## 91. scn-047 DRF-1 as of 2026-05-04 (quiet_drift)

- Epic: Fraud scoring, due 2026-05-01, 0 business days left
- **Label: red** (0.87): Fraud scoring has reached its 2026-05-01 due date with 15 points still open, so the date has effectively slipped.
- Risk: Pace is short of the plan: 15 of 19 tickets done, 15 points open
  - `evt_f9d3b2ba9548` 2026-03-16 07:32 dmitri.diallo created epic DRF-1 'Fraud scoring' (owner leila.sorensen, due 2026-05-01)
  - `evt_5a088bc85ff4` 2026-05-01 16:29 leila.sorensen changed status of DRF-22 'Fraud scoring: load test': In Progress -> Done
  - `evt_7416377a1c7a` 2026-05-01 11:16 gabriel.nakamura changed status of DRF-48 'Fraud scoring: migration script': In Review -> Done
- Action: Re-plan the remaining work with leila.sorensen: cut scope or add capacity.
- Action: Check with leila.sorensen whether anything is slowing the work that isn't in the tracker.
- Signals: burn_gap (3)
- Verdict: ok

## 92. scn-049 ROK-5 as of 2026-03-30 (late_scare)

- Epic: Data export API, due 2026-04-24, 19 business days left
- **Label: green** (0.86): Data export API is progressing steadily: 4 of 10 tickets done with 19 business days to 2026-04-24. Nothing threatens the date.
- Verdict: ok

## 93. scn-050 OBS-3 as of 2026-09-07 (blocked_review)

- Epic: Team workspaces, due 2026-09-11, 4 business days left
- **Label: red** (0.86): The infra team's review of OBS-44 is holding up Team workspaces, and only 4 business days remain before 2026-09-11. The date is unlikely to hold without intervention.
- Risk: OBS-44 is waiting on the infra team's review
  - `evt_584d9a2304c2` 2026-08-20 15:02 #obsidian-eng marta.fontaine (thread reply): "Still waiting on infra. OBS-49 and OBS-55 depend on it, so we can't proceed on those until it lands."
  - `evt_3f650e0b803b` 2026-08-21 09:48 #obsidian-eng dmitri.velasquez (thread reply): "Escalated to the infra EM, they're heads-down on an incident review."
  - `evt_b339f57112eb` 2026-08-25 11:14 #obsidian-eng marta.fontaine (thread reply): "Honestly not sure. We're waiting on the infra team for OBS-44, and 2 tickets are stuck behind it."
- Action: Ask marta.fontaine which dependent work can start before OBS-44 merges.
- Action: Escalate the OBS-44 review with the infra team's lead and agree a review date.
- Signals: stale_ticket (2); reopened (1); burn_gap (3); blocker_language (2)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the blocking team, ticket or start date without packet evidence for it; now names only what the packet shows).

## 94. scn-050 OBS-4 as of 2026-08-24 (healthy)

- Epic: Support chat widget, due 2026-09-25, 24 business days left
- **Label: green** (0.82): Support chat widget is progressing steadily: 14 of 27 tickets done with 24 business days to 2026-09-25. Nothing threatens the date.
- Verdict: ok

## 95. scn-051 DRF-4 as of 2026-08-31 (due_date_churn)

- Epic: Rate limiter, due 2026-09-10, 8 business days left
- **Label: red** (0.79): The due date has already moved from 2026-09-04 to 2026-09-10. DRF-51 ran long because the legacy code path turned out messier than expected.
- Risk: DRF-51 is taking longer than planned: the legacy code path
  - `evt_461d11671f71` 2026-08-25 15:35 #driftwood-eng lars.andersen: "Moving Rate limiter (DRF-4) to Sep 10: the legacy code path needs more time."
  - `evt_a0e92cf962c0` 2026-08-20 11:18 #driftwood-eng tariq.obi: "DRF-51 is taking longer than planned: the legacy code path turned out messier than expected."
  - `evt_f679991f64f6` 2026-08-20 11:49 #driftwood-eng tariq.obi (thread reply): "Probably a few days. I'll know more by the end of the week."
- Risk: Due date pushed 1 time(s), now 2026-09-10 (originally 2026-09-04)
  - `evt_ab902ebd4b00` 2026-08-25 15:30 lars.andersen changed due date of DRF-4 'Rate limiter': 2026-09-04 -> 2026-09-10
- Action: Ask tariq.obi for a re-estimate of the remaining work before agreeing another date.
- Action: Confirm the new date with stakeholders and what it depends on.
- Signals: due_date_pushed (2); burn_gap (3)
- Verdict: ok

## 96. scn-052 EMB-1 as of 2026-08-17 (noisy_healthy)

- Epic: Billing portal, due 2026-09-04, 14 business days left
- **Label: green** (0.87): Lots of activity on Billing portal, but nothing that threatens 2026-09-04: recent hiccups were fixed quickly.
- Verdict: ok

## 97. scn-052 EMB-2 as of 2026-08-03 (blocked_review)

- Epic: Inventory sync, due 2026-08-07, 4 business days left
- **Label: red** (0.85): The data platform team's review of EMB-27 is holding up Inventory sync, and only 4 business days remain before 2026-08-07. The date is unlikely to hold without intervention.
- Risk: EMB-27 is waiting on the data platform team's review
  - `evt_fbd8b88e9cf8` 2026-07-23 15:02 #ember-eng nikhil.mensah (thread reply): "Still waiting on data platform. EMB-30 and EMB-33 and EMB-36 depend on it, so we can't proceed on those until it lands."
  - `evt_c2b69bd18152` 2026-07-28 11:14 #ember-eng nikhil.mensah (thread reply): "Honestly not sure. We're waiting on the data platform team for EMB-27, and 3 tickets are stuck behind it."
- Action: Tell stakeholders the 2026-08-07 date depends on the data platform review.
- Action: Escalate the EMB-27 review with the data platform team's lead and agree a review date.
- Signals: stale_ticket (1); stale_ticket (1); reopened (1); burn_gap (3); owner_overload (1); blocker_language (3)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the blocking team, ticket or start date without packet evidence for it; now names only what the packet shows).

## 98. scn-053 NIM-2 as of 2026-03-02 (quiet_drift)

- Epic: Feature flags service, due 2026-04-03, 24 business days left
- **Label: green** (0.84): Work on Feature flags service has barely started, so there's no evidence of risk to 2026-04-03 yet.
- Verdict: ok

## 99. scn-055 TUN-3 as of 2026-05-18 (blocked_review)

- Epic: SSO integration, due 2026-07-03, 34 business days left
- **Label: green** (0.84): Work on SSO integration has barely started, so there's no evidence of risk to 2026-07-03 yet.
- Verdict: ok

## 100. scn-055 TUN-4 as of 2026-07-06 (due_date_churn)

- Epic: Tax calculation, due 2026-07-10, 4 business days left
- **Label: red** (0.75): Tax calculation was re-planned from 2026-07-03 to 2026-07-10. The work has taken longer than planned.
- Risk: Work is taking longer than planned
  - `evt_c62e2dd1bb4b` 2026-06-22 15:30 ada.banerjee changed due date of TUN-4 'Tax calculation': 2026-07-03 -> 2026-07-10
- Risk: Due date pushed 1 time(s), now 2026-07-10 (originally 2026-07-03)
  - `evt_c62e2dd1bb4b` 2026-06-22 15:30 ada.banerjee changed due date of TUN-4 'Tax calculation': 2026-07-03 -> 2026-07-10
- Action: Confirm the new date with stakeholders and what it depends on.
- Action: Ask esme.park for a re-estimate of the remaining work before agreeing another date.
- Signals: due_date_pushed (2); burn_gap (2)
- Verdict: ok after fix. Before the fix: wrong (rating right; it named the ticket that ran long and its cause, but the packet didn't show them (the cited note gave another reason, or no note was in the packet); now states only the push).
