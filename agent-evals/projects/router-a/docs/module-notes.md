# Module notes

`router/models.py` defines the three domain dataclasses used across the
package: `Parcel` (id, weight_kg, kind, zone — kind being "standard",
"fragile", or "hazmat"), `Vehicle` (id and type — "bike", "van", or
"truck"), and `Route` (a vehicle_id plus the list of parcels assigned to
it). `router/utils.py` holds two small helpers over those models:
`total_weight` sums the `weight_kg` of a collection of parcels, and
`by_id` indexes an iterable of parcels or vehicles into a dict keyed by
each item's `id`.
