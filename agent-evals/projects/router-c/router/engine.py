"""Route assignment engine."""

from .constraints import COST_PER_STOP, VEHICLE_LIMITS, can_carry
from .errors import InfeasibleError
from .models import Route


def plan_zones(parcels):
    """Group parcel ids by delivery zone."""
    out = {}
    for p in parcels:
        out.setdefault(p.zone, []).append(p.id)
    return out


def assign_routes(parcels, vehicles):
    """Assign each parcel to the cheapest feasible vehicle.

    Feasible means can_carry() plus the vehicle's remaining payload
    (limits in constraints.py are cumulative per vehicle). Raises
    InfeasibleError if no vehicle can legally take a parcel.
    Returns one Route per vehicle used, in first-use order.
    """
    routes = {}
    used_kg = {}
    for p in parcels:
        candidates = [
            v for v in vehicles
            if v.type in COST_PER_STOP
            and can_carry(p, v.type)
            and used_kg.get(v.id, 0.0) + p.weight_kg <= VEHICLE_LIMITS[v.type]
        ]
        if not candidates:
            raise InfeasibleError(f"no vehicle can carry parcel {p.id}")
        best = min(candidates, key=lambda v: COST_PER_STOP[v.type])
        used_kg[best.id] = used_kg.get(best.id, 0.0) + p.weight_kg
        routes.setdefault(best.id, Route(best.id)).parcels.append(p)
    return list(routes.values())


def max_parcel_weight(vehicle_type):
    """Max single-parcel weight (kg) for a vehicle class; 0 if unknown."""
    return VEHICLE_LIMITS.get(vehicle_type, 0)
