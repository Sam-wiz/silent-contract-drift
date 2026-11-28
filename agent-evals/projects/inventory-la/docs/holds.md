# Hold semantics

How `reserve()` allocates stock. The rules of record live in
`inventory/holds.py`; change them only with inventory-control sign-off.

## FEFO allocation order

`pick_lots()` sorts candidate lots (matching SKU, `on_hand > 0`) by
`(expiry, id)` — earliest expiry first, ties broken by lot id. Ops relies
on this so perishables ship before they rot.

## Minimum remainder

A partial take may not strand a small remainder. If taking `n` units from a
lot would leave fewer than `MIN_REMAINING` (5) units on hand, the lot is
skipped — the take must be the whole lot or nothing. `max_reservable()`
gives the largest allowed partial take: `on_hand - MIN_REMAINING`.

Consequence: an order can fail even when total on hand covers it (e.g.
requesting 9 from a single 10-unit lot strands 1, so the lot is skipped and
`reserve()` raises `ReservationError`).

## Oversell

A hard failure. `take` is capped at `lot.on_hand`; if the order cannot be
filled from candidates, `reserve()` raises `ReservationError` rather than
allocating stock that doesn't exist.

## TTL

Every `Hold` expires `HOLD_TTL_SECONDS` (900 s) after creation:
`hold.expires_at = now + HOLD_TTL_SECONDS`. Holds past expiry are expected
to release their stock (v1.1: expired holds had locked stock overnight).

## Return value

`reserve()` returns a `Hold(order_id, allocations, expires_at)` where
`allocations` maps `lot_id -> qty` in FEFO fill order.
