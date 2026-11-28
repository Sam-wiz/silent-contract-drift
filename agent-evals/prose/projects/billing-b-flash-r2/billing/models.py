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

    def __str__(self):
        return f"Invoice {self.id} ({self.customer}): {fmt(self.balance_cents)} due {self.due.isoformat()}"
