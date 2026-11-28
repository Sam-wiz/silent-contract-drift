# Module notes

`router/models.py` defines the domain dataclasses: `Parcel` (id, weight in kg,
kind — standard/fragile/hazmat — and delivery zone), `Vehicle` (id and class —
bike/van/truck), and `Route` (a vehicle id plus its list of assigned parcels).
Each class has a compact `__str__` for logging.

`router/utils.py` holds two shared helpers: `total_weight`, which sums
`Parcel.weight_kg` over an iterable, and `by_id`, which indexes an iterable of
`Parcel` or `Vehicle` objects into a dict keyed on their `id`.
