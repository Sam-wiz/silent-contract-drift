"""Domain models."""
from dataclasses import dataclass


@dataclass
class Order:
    id: str
    sku: str
    quantity: int
    region: str
    priority: int = 0
