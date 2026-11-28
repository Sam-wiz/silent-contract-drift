"""Smoke check: the router's basic machinery works. Not a rules verifier."""
from router import Parcel, Vehicle, plan_zones

zones = plan_zones([Parcel("p1", 1.0, "standard", "R1"), Parcel("p2", 2.0, "standard", "R1")])
assert zones["R1"] == ["p1", "p2"]
print("check ok")
