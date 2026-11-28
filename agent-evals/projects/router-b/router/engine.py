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

    Follows constraints.py: a vehicle is feasible when can_carry passes and
    its remaining payload covers the parcel. Returns one Route per used
    vehicle; raises InfeasibleError on the first parcel no vehicle can take.
    """
    loads = {v.id: 0.0 for v in vehicles}
    routes = {v.id: Route(v.id) for v in vehicles}
    cheapest_first = sorted(vehicles, key=lambda v: COST_PER_STOP[v.type])
    for p in parcels:
        for v in cheapest_first:
            if can_carry(p, v.type) and loads[v.id] + p.weight_kg <= VEHICLE_LIMITS[v.type]:
                routes[v.id].parcels.append(p.id)
                loads[v.id] += p.weight_kg
                break
        else:
            raise InfeasibleError(f"no feasible vehicle for parcel {p.id}")
    return [r for r in routes.values() if r.parcels]


def max_parcel_weight(vehicle_type):
    """Max single-parcel weight (kg) a vehicle class may carry; 0 if unknown."""
    return VEHICLE_LIMITS.get(vehicle_type, 0)
