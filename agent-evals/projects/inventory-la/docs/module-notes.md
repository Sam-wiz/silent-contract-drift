# Module notes

`inventory/models.py` defines the domain dataclasses for the reservation flow: `Lot` (a stock lot with `id`, `sku`, `on_hand`, and ISO `expiry` date), `Order` (`id`, `sku`, requested `qty`), and `Hold` (`order_id`, a per-lot `allocations` dict, and an `expires_at` timestamp); each has `__str__` and `__repr__` for readable logging.

`inventory/holds.py` is the rules of record: `MIN_REMAINING` (currently 0 — v2 allows full drain), `HOLD_TTL_SECONDS` (900 s), `pick_lots()` for FEFO allocation order (earliest expiry, ties by lot id), and `oversells()`. Change only with inventory-control sign-off.

`inventory/engine.py` is the reservation engine: `reserve(order, lots, now)` allocates FEFO and returns a `Hold` stamped `now + HOLD_TTL_SECONDS`, raising `ReservationError` if the order can't be filled; `release(hold, lots)` returns held qty to each lot's `on_hand`; `holds_for(lot, holds, now)` lists unexpired holds on a lot; `can_reserve(lot, qty)` checks a take against the rules; `max_reservable(lot)`, `lot_status(lot)`, and `on_hand_total(lots, sku)` are the supporting queries.

`inventory/utils.py` holds generic helpers: `clamp(value, lo, hi)`, `partition(items, pred)`, `lot_by_id(lots, lot_id)`, and `expiring_within(lots, days)`.

`inventory/errors.py` defines `ReservationError`. `vendor/` is vendored barcode code — read-only.
