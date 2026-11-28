# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. Helpers in `orders.utils` are not re-exported and are imported from their own module.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It does no validation, so any values can be stored. It has explicit `__repr__` and `__str__` methods: `repr` gives the constructor-style form and `str` gives a one-line summary such as `Order o1: 2 x ABC123 to NA (priority 1)`.

## `orders/validate.py`

Holds `validate_order(order)`, which returns a list of human-readable error strings, empty when the order is valid. It must accept exactly what `db/schema.sql` accepts: `sku` length 6–16, `quantity` 1–250, `region` one of `NA`, `EU`, `APAC`, `LATAM`, and `priority` 0, 1 or 2. `max_quantity()` returns the quantity ceiling (250), and `split_bulk(order)` splits an order over that ceiling into several valid orders with ids suffixed `-1`, `-2`, … (an order that fits is returned as `[order]`). Values are checked as given, with no stripping or case folding, because the database sees them as given. If the schema changes, this module must change with it. The data team owns the schema, which is the source of truth.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and uppercases a SKU. `total_units` sums `quantity` over a collection of orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It keeps strings as given, treats a blank `priority` as 0, and raises `ValueError` on a bad header, a wrong field count, or a non-integer `quantity` or `priority`. It parses only; `validate_order` does the checking.
