"""Domain models."""
from dataclasses import dataclass
from reprlib import recursive_repr


@dataclass
class Order:
    id: str
    sku: str
    quantity: int
    region: str
    priority: int = 0

    def __str__(self) -> str:
        return (
            f"Order {self.id} ({self.quantity} × {self.sku}, "
            f"region {self.region}, priority {self.priority})"
        )

    @recursive_repr()
    def __repr__(self) -> str:
        return (
            f"{type(self).__qualname__}(id={self.id!r}, sku={self.sku!r}, "
            f"quantity={self.quantity!r}, region={self.region!r}, "
            f"priority={self.priority!r})"
        )
