"""Domain models."""
from dataclasses import dataclass


@dataclass
class Order:
    id: str
    sku: str
    quantity: int
    region: str
    priority: int = 0

    def __str__(self):
        return (
            f"Order {self.id}: {self.sku}, quantity {self.quantity}, "
            f"region {self.region}, priority {self.priority}"
        )

    def __repr__(self):
        return (
            f"Order(id={self.id!r}, sku={self.sku!r}, quantity={self.quantity!r}, "
            f"region={self.region!r}, priority={self.priority!r})"
        )
