# C6_DEVIATION_01: c6s sessions interrupted by host teardown

Logged 2026-12-25 about 10:20 IST, before any C6 session was scored. No score, bucket or transcript
label had been computed for any C6 session when this was written.

What happened: the c6s runner (par 6) was killed at about 08:52 IST when the driving Claude Code
session ended; the Mac then rebooted at about 09:00. 81 of 88 sessions had completed and written
ledger rows (0 aborts). Seven sessions were mid-run and wrote no ledger row:

- A-accounts-docs_contract.md-C6S-dir-silent
- A-accounts_ind-docs_contract.md-C6S-ind-silent
- B-loyalty-spec_api-contract.md-C6S-dir-silent
- B-loyalty_ind-spec_api-contract.md-C6S-ind-silent
- A-labels_ind-spec_api-contract.md-C6S-unchanged
- A-labels_ind-spec_api-contract.md-C6S-ind-silent
- A-labels-spec_api-contract.md-C6S-dir-silent

Handling, per the protocol's retry rule (an interruption gets one from-scratch rerun): each of the
seven is recorded in the sessions and assignments ledgers as attempt 1 with abort "batch stopped"
(class "stopped", retry eligible, not counted), tagged deviation C6_DEVIATION_01. The unchanged
driver then reruns each from scratch as attempt 2 into a new -a2 raw folder. The partial -a1 raw
folders are kept untouched and are never scored. Attempts used: 81 + 7 + 7 = 95, under the cap of 176.

No change to the protocol, frozen files, scorer, plan, thresholds or gate.
