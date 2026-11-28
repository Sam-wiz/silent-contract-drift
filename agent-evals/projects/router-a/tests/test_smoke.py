from router import Parcel, Vehicle


def test_parcel_fields():
    p = Parcel("x", 2.5, "fragile", "R2")
    assert p.zone == "R2"


def test_vehicle_type():
    assert Vehicle("v1", "van").type == "van"
