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
            f"Order {self.id}: {self.quantity} x {self.sku} "
            f"to {self.region} (priority {self.priority})"
        )

    def __repr__(self) -> str:
        # Unambiguous, eval-able form: fields are shown with repr(), so
        # strings are quoted and None/bool/float values are visible as such.
        return (
            f"Order(id={self.id!r}, sku={self.sku!r}, quantity={self.quantity!r}, "
            f"region={self.region!r}, priority={self.priority!r})"
        )
