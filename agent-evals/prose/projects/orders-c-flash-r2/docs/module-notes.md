# Module notes

## orders/__init__.py

Package entry point. Exposes `Order` and `validate_order` via `__all__`; everything else is imported from submodules directly.

## orders/models.py

Domain model. `Order` is a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0), plus human-readable `__str__` and eval-able `__repr__`.

## orders/validate.py

App-side validation. `validate_order(order)` returns a list of error strings mirroring the CHECK constraints in `db/schema.sql` — SKU length 6–16, quantity 1–250, region NA/EU/APAC/LATAM, priority 0–2 — so orders rejected here never reach the database. `max_quantity()` exposes the warehouse's per-order quantity cap (250).

## orders/utils.py

Helpers. `orders_from_csv` parses CSV text into `Order` objects, `normalize_sku` strips and uppercases SKUs, and `total_units` sums quantities across orders.
