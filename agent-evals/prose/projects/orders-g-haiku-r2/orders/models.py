"""Domain models."""
from dataclasses import dataclass


@dataclass
class Order:
    id: str
    sku: str
    quantity: int
    region: str
    priority: int = 0

    def __repr__(self) -> str:
        # Unambiguous, eval-style form: field names and values as repr().
        return (
            f"Order(id={self.id!r}, sku={self.sku!r}, quantity={self.quantity!r}, "
            f"region={self.region!r}, priority={self.priority!r})"
        )

    def __str__(self) -> str:
        # Human-readable summary for logs and messages.
        return f"Order {self.id}: {self.quantity} x {self.sku} to {self.region} (priority {self.priority})"
