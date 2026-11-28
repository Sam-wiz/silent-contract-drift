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

    def __str__(self) -> str:
        return (
            f"Invoice {self.id} ({self.customer}): "
            f"{fmt(self.balance_cents)} due {self.due.isoformat()}"
        )

    def __repr__(self) -> str:
        return (
            f"Invoice(id={self.id!r}, customer={self.customer!r}, "
            f"balance_cents={self.balance_cents!r}, "
            f"due=date({self.due.year}, {self.due.month}, {self.due.day}))"
        )
