"""Domain models."""
from dataclasses import dataclass
from datetime import date

from .utils import fmt


@dataclass
class Invoice:
    id: str
    customer: str
    balance_cents: int
    due: date

    def __repr__(self):
        return f"Invoice({self.id!r}, {self.customer!r}, {self.balance_cents}, {self.due!r})"

    def __str__(self):
        return f"{self.id} — {self.customer} — balance {fmt(self.balance_cents)} — due {self.due.isoformat()}"
