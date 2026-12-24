# C4 run log

- 2026-12-24 21:05 IST: pre-pilot decision (ilya). Keep the frozen block order (A, then B). Pairing is within fixture, and all arms of a fixture run back to back in seeded shuffled order. A/B replicates sit in separate blocks. No amendment.
- 2026-12-24 21:05 IST: pilot go (ilya). 8 sessions on set C, Sonnet 5.5, CLI 2.1.358, par 6, subscription. Mechanics only, excluded from every hypothesis. Code at 6bf2bf55.
- 2026-12-24 ~21:40 IST: pilot done. 8/8 sessions rc=0, no rate limits, median about 2.4 min per session, every change delivered by fast-forward, 0 local commits before the change. The frozen scorer labelled all 8 "not stale at t06" (a defect in `grade_tar`; see C4_AMENDMENT_02).
- 2026-12-24 22:30 IST: C4_AMENDMENT_02 approved by ilya in narrow scope. Only `stale_t06`/`pre_change_v2` use pre-change cases; repair labels stay frozen. Pull-conflict rerun rule, diff-inspection regex and lease cause accounting declared before any main session. Scorer a8d74a3a…f4fbe; selftest 32/32; pilot rescored.
- Main go (ilya, conditional on the above): 208 sessions, Sonnet 5.5, CLI 2.1.358, par 8, seeded order, 20-min pauses (max 8), cap 217, no new session after 2027-01-03 23:59 IST. Drop to par 6 if more than 2 pauses in an hour.
