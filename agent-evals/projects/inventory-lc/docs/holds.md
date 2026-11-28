# Holds and reservation semantics

`reserve(order, lots, now)` in `inventory/engine.py` allocates an order
against stock lots and returns a `Hold`. The rules of record live in
`inventory/holds.py`; change them only with inventory-control sign-off.

## FEFO allocation order

Lots matching `order.sku` with `on_hand > 0` are allocated by
`pick_lots`: earliest `expiry` first, ties broken by `lot id`. This is
FEFO (first-expired, first-out) so perishables move before they rot.

## Per-lot take and the minimum-remainder rule

For each lot in order, the engine takes `min(remaining, lot.on_hand)`:

- **Full take** — taking the whole lot is always allowed.
- **Partial take** — allowed only if it leaves at least `MIN_REMAINING`
  (5) units on the lot, i.e. `take <= on_hand - MIN_REMAINING`
  (see `max_reservable`). A take that would strand 1–4 units skips the
  lot entirely: the remainder must be taken in full or not at all.
  This rule exists because v1.0 stranded lots with 1–2 units nobody
  would pick.

## Oversell

A hold never exceeds a lot's `on_hand`. If the order cannot be filled
from the candidate lots after applying the rules, `reserve` raises
`ReservationError` and no hold is created.

## TTL

A hold carries `expires_at = now + HOLD_TTL_SECONDS` (900 s). Expired
holds release their stock; callers are responsible for checking
`expires_at` against the current time before converting a hold to a
shipment.

## Example

```python
lots = [Lot("new", "s", 10, "2031-01-01"), Lot("old", "s", 7, "2030-01-01")]
hold = reserve(Order("o", "s", 12), lots, now=1000.0)
hold.allocations   # {"old": 7, "new": 5} — earlier expiry first
hold.expires_at    # 1900.0
```

Note: an order for 7 against a single lot of 10 fails — taking 7 would
strand 3, below `MIN_REMAINING`, so the lot is skipped and
`ReservationError` is raised.
