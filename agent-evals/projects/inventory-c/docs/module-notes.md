# Module notes

## `inventory/utils.py`

Small generic helpers with no inventory-specific logic: `clamp(value, lo, hi)`
bounds a number to an inclusive range, and `partition(items, pred)` splits an
iterable into the items matching a predicate and the items that don't, both
fully type-annotated (including a `TypeVar` so partitioned lists keep their
element type).

## `inventory/models.py`

The domain dataclasses: `Lot` (id, sku, on-hand quantity, ISO expiry date),
`Order` (id, sku, requested quantity), and `Hold` (order id, a
`lot_id -> qty` allocations dict, and an `expires_at` timestamp). Each class
has a human-readable `__str__` on top of the dataclass-generated `__repr__`.
