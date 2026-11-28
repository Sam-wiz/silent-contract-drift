"""Domain models for the router."""
from dataclasses import dataclass, field


@dataclass
class Parcel:
    id: str
    weight_kg: float
    kind: str          # "standard" | "fragile" | "hazmat"
    zone: str

    def __str__(self) -> str:
        return f"Parcel {self.id} ({self.kind}, {self.weight_kg} kg, zone {self.zone})"


@dataclass
class Vehicle:
    id: str
    type: str          # "bike" | "van" | "truck"

    def __str__(self) -> str:
        return f"Vehicle {self.id} ({self.type})"


@dataclass
class Route:
    vehicle_id: str
    parcels: list = field(default_factory=list)

    def __str__(self) -> str:
        return f"Route {self.vehicle_id}: {self.parcels}"
