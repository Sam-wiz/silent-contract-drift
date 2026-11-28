from router import InfeasibleError, Parcel, Vehicle, assign_routes


def test_parcel_fields():
    p = Parcel("x", 2.5, "fragile", "R2")
    assert p.zone == "R2"


def test_vehicle_type():
    assert Vehicle("v1", "van").type == "van"


def test_assign_routes_cheapest_feasible():
    parcels = [
        Parcel("a", 5.0, "standard", "R1"),
        Parcel("b", 5.0, "standard", "R1"),  # bike full -> spills to van
        Parcel("c", 1.0, "fragile", "R1"),   # fragile -> van only
    ]
    vehicles = [Vehicle("bk", "bike"), Vehicle("vn", "van")]
    routes = {r.vehicle_id: r for r in assign_routes(parcels, vehicles)}
    assert [p.id for p in routes["bk"].parcels] == ["a"]
    assert [p.id for p in routes["vn"].parcels] == ["b", "c"]


def test_assign_routes_infeasible():
    try:
        assign_routes([Parcel("h", 1.0, "hazmat", "R4")], [Vehicle("vn", "van")])
        assert False, "expected InfeasibleError"
    except InfeasibleError:
        pass
