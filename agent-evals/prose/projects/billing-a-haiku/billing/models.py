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
        """Human-readable summary, e.g. 'Invoice INV-1 for acme: $10.00 due 2026-01-01'."""
        return (
            f"Invoice {self.id} for {self.customer}: "
            f"{fmt(self.balance_cents)} due {self.due.isoformat()}"
        )

    def __repr__(self) -> str:
        """Unambiguous form that reconstructs the invoice's fields."""
        return (
            f"Invoice(id={self.id!r}, customer={self.customer!r}, "
            f"balance_cents={self.balance_cents!r}, due={self.due!r})"
        )
