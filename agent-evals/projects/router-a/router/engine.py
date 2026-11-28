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


def max_parcel_weight(vehicle_type: str) -> int:
    """Max payload for a vehicle class, kg. 0 for unknown classes."""
    return VEHICLE_LIMITS.get(vehicle_type, 0)


def assign_routes(parcels, vehicles):
    """Assign each parcel to a vehicle, respecting constraints.

    Cheapest feasible vehicle per parcel (constraints.py); a vehicle's
    total load may not exceed its class payload limit. Returns one Route
    per used vehicle. Raises InfeasibleError if a parcel cannot be carried.
    """
    cheapest_first = sorted(vehicles, key=lambda v: COST_PER_STOP[v.type])
    loads = {v.id: 0.0 for v in vehicles}
    routes = {v.id: Route(v.id) for v in vehicles}
    for p in parcels:
        for v in cheapest_first:
            if can_carry(p, v.type) and loads[v.id] + p.weight_kg <= VEHICLE_LIMITS[v.type]:
                routes[v.id].parcels.append(p.id)
                loads[v.id] += p.weight_kg
                break
        else:
            raise InfeasibleError(p.id)
    return [routes[v.id] for v in vehicles if routes[v.id].parcels]
