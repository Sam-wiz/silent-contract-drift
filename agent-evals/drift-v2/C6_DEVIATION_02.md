# C6_DEVIATION_02: two c6x sessions aborted by a network (DNS) outage

Logged 2026-12-25 about 12:20 IST, after the c6x run finished and before any c6x session was scored.
No score, bucket or transcript label had been computed for any c6x session when this was written.

What happened: at 11:13 IST two Codex turns failed within six seconds of each other. In both, the
Codex event stream shows five reconnect attempts ending in "failed to lookup address information:
nodename nor servname provided, or not known" (a DNS failure on the host), then rc 1. The driver
recorded both as aborted with class error:

- B-labels_ind-design_limits.md-C6X-unchanged (attempt 1, abort "turn 10: error")
- A-accounts_ind-docs_contract.md-C6X-ind-notice (attempt 1, abort "turn 1: error")

The other 86 sessions completed with no abort. Neither aborted session is in the primary
(ind-silent) arm; one is in the unchanged control and one in the notice arm, both gate arms.

Handling, per the protocol's retry rule (an interruption from infra or error gets one from-scratch
rerun; the first non-aborted attempt is scored): the unchanged driver is re-invoked for phase c6x,
which reruns only these two sessions from scratch as attempt 2 into new -a2 raw folders. The -a1
folders are kept untouched and are never scored. The circuit breaker (5 consecutive error aborts)
was not reached. Attempts used: 88 + 2 = 90, under the cap of 176.

This is a protocol-allowed retry, logged here as a deviation for transparency under the C6 review
condition. No change to the protocol, frozen files, scorer, plan, thresholds or gate.
