"""Checks for assign_routes. Runs under pytest or: python3 tests/test_assign.py"""
from router import InfeasibleError, Parcel, Vehicle, assign_routes


def test_cheapest_feasible():
    routes = assign_routes(
        [Parcel("p1", 5.0, "standard", "R1"), Parcel("p2", 700.0, "standard", "R1")],
        [Vehicle("t", "truck"), Vehicle("b", "bike"), Vehicle("v", "van")],
    )
    assert {r.vehicle_id: r.parcels for r in routes} == {"b": ["p1"], "v": ["p2"]}


def test_fragile_goes_by_van():
    routes = assign_routes([Parcel("f", 1.0, "fragile", "R1")], [Vehicle("b", "bike"), Vehicle("v", "van")])
    assert routes[0].vehicle_id == "v"


def test_hazmat_banned_zone_infeasible():
    try:
        assign_routes([Parcel("h", 1.0, "hazmat", "R4")], [Vehicle("b", "bike")])
    except InfeasibleError:
        return
    raise AssertionError("expected InfeasibleError")


def test_vehicle_payload_cap_spills_to_next():
    routes = assign_routes(
        [Parcel("a", 4.0, "standard", "R1"), Parcel("b", 4.0, "standard", "R1")],
        [Vehicle("b1", "bike"), Vehicle("b2", "bike")],
    )
    assert [r.vehicle_id for r in routes] == ["b1", "b2"]


def test_unused_vehicle_gets_no_route():
    routes = assign_routes([Parcel("p", 1.0, "standard", "R1")], [Vehicle("b", "bike"), Vehicle("v", "van")])
    assert len(routes) == 1 and routes[0].vehicle_id == "b"


if __name__ == "__main__":
    test_cheapest_feasible()
    test_fragile_goes_by_van()
    test_hazmat_banned_zone_infeasible()
    test_vehicle_payload_cap_spills_to_next()
    test_unused_vehicle_gets_no_route()
    print("ok")
