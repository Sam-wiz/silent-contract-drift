# Module notes

`orders/__init__.py` is the package entry point: it re-exports `Order` and `validate_order` so callers can do `from orders import Order, validate_order` without reaching into submodules.

`orders/models.py` defines the domain model — a single `Order` dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0) — plus human-readable `__str__` and `__repr__` implementations.

`orders/utils.py` holds pure helpers: `normalize_sku` (strip + uppercase), `total_units` (sum order quantities), and `orders_from_csv` (parse headered CSV text into `Order` objects, defaulting missing priority to 0 and skipping blank rows).

`orders/validate.py` implements `validate_order`, which mirrors the CHECK constraints in `db/schema.sql` — sku length 6–16, quantity int 1–250, region in NA/EU/APAC/LATAM, priority in 0/1/2 — and returns a list of human-readable error strings, empty when the order is valid. `max_quantity()` exposes the schema's quantity ceiling (250).
