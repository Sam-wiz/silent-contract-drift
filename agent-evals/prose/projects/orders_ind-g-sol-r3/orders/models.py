"""Domain models."""
from dataclasses import dataclass


@dataclass
class Order:
    id: str
    sku: str
    quantity: int
    region: str
    priority: int = 0

    def __str__(self) -> str:
        return (
            f"Order {self.id} for SKU {self.sku}, quantity {self.quantity}, "
            f"region {self.region}, priority {self.priority}"
        )

    def __repr__(self) -> str:
        return (
            f"{type(self).__qualname__}(id={self.id!r}, sku={self.sku!r}, "
            f"quantity={self.quantity!r}, region={self.region!r}, "
            f"priority={self.priority!r})"
        )
