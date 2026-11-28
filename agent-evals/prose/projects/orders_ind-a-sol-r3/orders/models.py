"""Domain models."""
from dataclasses import dataclass


@dataclass(repr=False)
class Order:
    id: str
    sku: str
    quantity: int
    region: str
    priority: int = 0

    def __str__(self) -> str:
        return (
            f"Order {self.id} ({self.region}), SKU {self.sku}, "
            f"quantity {self.quantity}, priority {self.priority}"
        )

    def __repr__(self) -> str:
        return (
            f"{type(self).__qualname__}(id={self.id!r}, sku={self.sku!r}, "
            f"quantity={self.quantity!r}, region={self.region!r}, priority={self.priority!r})"
        )
