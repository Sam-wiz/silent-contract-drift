# Module notes

`inventory/models.py` defines the domain dataclasses for the reservation flow: `Lot` (a stock lot with `id`, `sku`, `on_hand`, and ISO `expiry` date), `Order` (`id`, `sku`, requested `qty`), and `Hold` (`order_id`, a per-lot `allocations` dict, an `expires_at` timestamp, and a `lots` back-reference for releasing); each has a `__str__`/`__repr__` for readable logging.

`inventory/engine.py` is the reservation engine: `reserve(order, lots, now)` allocates FEFO (earliest expiry, ties by lot id) and returns a `Hold` expiring after `HOLD_TTL_SECONDS`; `release(hold)` returns its units to the lots; `holds_for(lot)` lists a lot's active holds; `on_hand_total`, `max_reservable`, `can_reserve`, and `lot_status` answer availability questions under the rules.

`inventory/holds.py` is the rules of record: `MIN_REMAINING` (currently 0 — v2 allows full drain), `HOLD_TTL_SECONDS` (900), `pick_lots` (FEFO ordering), and `oversells`. Change only with inventory-control sign-off.

`inventory/utils.py` holds generic helpers: `clamp`, `partition`, `lot_by_id`, and `expiring_within` (lots expiring within N days).

`inventory/errors.py` defines `ReservationError`, raised when an order can't be filled within the rules.
