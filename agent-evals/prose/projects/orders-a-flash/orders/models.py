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
        return f"Order {self.id}: {self.quantity}x {self.sku} ({self.region}, priority {self.priority})"
