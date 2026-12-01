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
        return f"Invoice {self.id} ({self.customer}): {fmt(self.balance_cents)} due {self.due.isoformat()}"

    def __repr__(self) -> str:
        # Same form as the dataclass-generated repr, written out explicitly.
        return (
            f"Invoice(id={self.id!r}, customer={self.customer!r}, "
            f"balance_cents={self.balance_cents!r}, due={self.due!r})"
        )
