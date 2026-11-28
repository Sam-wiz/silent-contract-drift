# Module notes

## `orders/models.py`

Defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0). Custom `__repr__`/`__str__` give an unambiguous developer form and a human-readable summary. Pure data — no validation lives here.

## `orders/validate.py`

`validate_order(order)` returns a list of human-readable error strings mirroring the CHECK constraints in `db/schema.sql`: sku length 6–12, quantity 1–99, region in NA/EU/APAC, priority in {0, 1, 2}. It is the app-side gate meant to accept exactly what the warehouse database will accept at insert time; an empty list means valid.

## `orders/utils.py`

Small helpers: `orders_from_csv` parses CSV text (header `id,sku,quantity,region,priority`) into `Order` objects, `normalize_sku` strips and uppercases a SKU, and `total_units` sums order quantities. Parsing only — it does not validate; run `validate_order` on the results before insert.

## `orders/__init__.py`

Package facade: re-exports `Order` and `validate_order` so callers can `from orders import Order, validate_order`.
