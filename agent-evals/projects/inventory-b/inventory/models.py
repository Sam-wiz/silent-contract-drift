"""Domain models for inventory."""
from dataclasses import dataclass, field


@dataclass
class Lot:
    id: str
    sku: str
    on_hand: int
    expiry: str          # ISO date

    def __str__(self) -> str:
        return f"Lot(id={self.id!r}, sku={self.sku!r}, on_hand={self.on_hand}, expiry={self.expiry!r})"


@dataclass
class Order:
    id: str
    sku: str
    qty: int

    def __str__(self) -> str:
        return f"Order(id={self.id!r}, sku={self.sku!r}, qty={self.qty})"


@dataclass
class Hold:
    order_id: str
    allocations: dict = field(default_factory=dict)   # lot_id -> qty
    expires_at: float = 0.0

    def __str__(self) -> str:
        return f"Hold(order_id={self.order_id!r}, allocations={self.allocations}, expires_at={self.expires_at})"
