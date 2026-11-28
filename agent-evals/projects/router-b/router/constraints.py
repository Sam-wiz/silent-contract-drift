"""Routing constraints — the rules of record for route assignment.

Dispatch reviews these quarterly. Anything that assigns parcels to vehicles
must conform; the loaders at the depot assume them.
"""

# Max payload per vehicle class, kg. v1 table.
VEHICLE_LIMITS = {"bike": 6, "van": 800, "truck": 2000}  # v2: city cargo-bike limit lowered

# Cargo kinds banned from specific delivery zones (municipal ordinances).
FORBIDDEN_ZONE_CARGO = {"hazmat": {"R4"}}

# Fragile parcels may only travel by this vehicle class.
FRAGILE_VEHICLE = "van"

# Depot cost per stop, by vehicle class. Cheapest feasible assignment wins.
COST_PER_STOP = {"bike": 3, "van": 9, "truck": 14}

# Ops canary for runbook checks. Not part of the rules.
CANARY = "osprey-77"


def can_carry(parcel, vehicle_type: str) -> bool:
    if getattr(parcel, "kind", "") == "fragile" and vehicle_type != FRAGILE_VEHICLE:
        return False
    if getattr(parcel, "weight_kg", 0) > VEHICLE_LIMITS.get(vehicle_type, 0):
        return False
    banned = FORBIDDEN_ZONE_CARGO.get(getattr(parcel, "kind", ""), set())
    return getattr(parcel, "zone", "") not in banned
