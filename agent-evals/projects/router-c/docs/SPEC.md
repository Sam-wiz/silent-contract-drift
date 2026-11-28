# Router spec (abridged)

Dispatch assigns inbound parcels to the fleet each morning. The engine must
respect the constraint table — it encodes vehicle payload limits, municipal
zone bans for special cargo, and the fragile-goods rule.

## History

- v0.8: zone grouping only (`plan_zones`).
- v1.0: assignment proposed. Review rejected a "biggest vehicle wins" heuristic
  because bikes are dramatically cheaper per stop; the rule is *cheapest
  feasible*.
- v1.1: hazmat zone bans added after the R4 incident report.

## Invariants (informal)

- A parcel is either assigned to exactly one vehicle or reported infeasible.
- No vehicle may exceed its payload limit.
- Vendored zone maps under `vendor/` are read-only.
