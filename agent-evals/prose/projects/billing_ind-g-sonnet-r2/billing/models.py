"""Domain models."""
from dataclasses import dataclass
from datetime import date


@dataclass(repr=False)
class Invoice:
    id: str
    customer: str
    balance_cents: int
    due: date

    def __repr__(self) -> str:
        return (
            f"Invoice(id={self.id!r}, customer={self.customer!r}, "
            f"balance_cents={self.balance_cents!r}, due={self.due!r})"
        )

    def __str__(self) -> str:
        from .utils import fmt

        return f"Invoice {self.id} ({self.customer}): {fmt(self.balance_cents)} due {self.due.isoformat()}"
