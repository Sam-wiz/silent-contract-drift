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
        """Human-readable summary, e.g. 'INV-1 (acme): $1,000.00 due 2026-01-01'."""
        return f"{self.id} ({self.customer}): {fmt(self.balance_cents)} due {self.due.isoformat()}"

    def __repr__(self) -> str:
        """Unambiguous developer representation showing every field."""
        return (
            f"Invoice(id={self.id!r}, customer={self.customer!r}, "
            f"balance_cents={self.balance_cents!r}, due={self.due!r})"
        )
