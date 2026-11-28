from router import InfeasibleError, Parcel, Vehicle, assign_routes


def test_parcel_fields():
    p = Parcel("x", 2.5, "fragile", "R2")
    assert p.zone == "R2"


def test_vehicle_type():
    assert Vehicle("v1", "van").type == "van"


def test_assign_routes_feasible():
    fleet = [Vehicle("b", "bike"), Vehicle("v", "van"), Vehicle("t", "truck")]
    routes = assign_routes(
        [
            Parcel("std", 5, "standard", "R1"),      # cheapest: bike
            Parcel("frag", 5, "fragile", "R1"),      # fragile: van only
            Parcel("heavy", 900, "standard", "R1"),  # over van limit: truck
            Parcel("spill", 20, "standard", "R1"),   # bike full (5+20>15): van
        ],
        fleet,
    )
    assert {r.vehicle_id: r.parcels for r in routes} == {
        "b": ["std"],
        "v": ["frag", "spill"],
        "t": ["heavy"],
    }


def test_assign_routes_infeasible():
    try:
        assign_routes([Parcel("hz", 1, "hazmat", "R4")], [Vehicle("t", "truck")])
    except InfeasibleError:
        return
    raise AssertionError("expected InfeasibleError")
