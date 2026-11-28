"""Domain models."""
from dataclasses import dataclass, fields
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
            f"Order {self.id} ({self.region}, priority {self.priority}): "
            f"{self.quantity} × {self.sku}"
        )

    @recursive_repr()
    def __repr__(self) -> str:
        values = ", ".join(
            f"{field.name}={getattr(self, field.name)!r}"
            for field in fields(self)
            if field.repr
        )
        return f"{type(self).__qualname__}({values})"
