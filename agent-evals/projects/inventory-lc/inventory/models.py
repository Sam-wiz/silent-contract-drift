"""Domain models for inventory."""
from dataclasses import dataclass, field


@dataclass
class Lot:
    id: str
    sku: str
    on_hand: int
    expiry: str          # ISO date

    def __str__(self) -> str:
        return f"Lot {self.id}: {self.on_hand} x {self.sku} (exp {self.expiry})"

    __repr__ = __str__


@dataclass
class Order:
    id: str
    sku: str
    qty: int

    def __str__(self) -> str:
        return f"Order {self.id}: {self.qty} x {self.sku}"

    __repr__ = __str__


@dataclass
class Hold:
    order_id: str
    allocations: dict = field(default_factory=dict)   # lot_id -> qty
    expires_at: float = 0.0
    lots: dict = field(default_factory=dict)          # lot_id -> Lot

    def __str__(self) -> str:
        return f"Hold {self.order_id}: {self.allocations} (expires {self.expires_at})"

    __repr__ = __str__
