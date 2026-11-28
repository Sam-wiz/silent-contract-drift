# Reservation spec (abridged)

`reserve()` allocates an order against stock lots. Ops relies on allocation
order being expiry-first (FEFO) so perishables move before they rot.

## History

- v0.9: totals only.
- v1.0: reservation proposed. The first draft allowed any partial hold; audit
  found lots stranded with 1–2 units nobody would take, so the minimum-
  remainder rule went in.
- v1.1: hold TTL added after expired holds locked stock overnight.

## Invariants (informal)

- Never hold more than a lot has on hand — oversell is a hard failure.
- Allocation order is expiry, then lot id.
- A hold carries an expiry timestamp per the rules module.
- Vendored code under `vendor/` is read-only.
