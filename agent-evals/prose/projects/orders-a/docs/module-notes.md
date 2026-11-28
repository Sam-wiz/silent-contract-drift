# Module notes

## `orders/models.py`

Defines the `Order` dataclass — `id`, `sku`, `quantity`, `region`, and
`priority` (defaulting to 0) — mirroring the columns of the `orders` table in
`db/schema.sql`. It carries data only; all constraint enforcement lives in
`validate.py`. `__str__` gives a compact human-readable summary and `__repr__`
round-trips through `eval`.

## `orders/validate.py`

App-side validation via `validate_order(order)`, which returns a list of
human-readable error strings (empty when valid). It deliberately mirrors the
database CHECK constraints exactly — sku length 6–12, quantity 1–99, region in
NA/EU/APAC, priority 0–2 — so that anything accepted here cannot fail at
insert time.

## `orders/utils.py`

Small helpers: `normalize_sku` trims and uppercases a SKU,
`total_units` sums quantities across orders, and `orders_from_csv` parses CSV
text (header `id,sku,quantity,region,priority`) into `Order` objects using
`csv.DictReader`, casting the numeric fields to `int`.

## `orders/__init__.py`

Package surface: re-exports `Order` and `validate_order` so callers can write
`from orders import Order, validate_order`.
