# Module notes

`router/models.py` defines the three domain dataclasses the router passes around: `Parcel` (id, weight in kg, cargo kind, destination zone), `Vehicle` (id and fleet class), and `Route` (a vehicle id plus the list of parcel ids assigned to it); each has a compact `__str__` for logging and debugging. `router/utils.py` holds the two shared helpers used alongside them: `total_weight`, which sums parcel weights over any iterable, and `by_id`, which indexes a collection of id-bearing objects into a lookup dict.
