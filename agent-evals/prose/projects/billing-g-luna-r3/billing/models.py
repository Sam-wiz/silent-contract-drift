"""Domain models."""
from dataclasses import dataclass
from datetime import date

@dataclass
class Invoice:
    id: str
    customer: str
    balance_cents: int
    due: date

    def __str__(self) -> str:
        from .utils import fmt

        return (
            f"Invoice {self.id} for {self.customer}: "
            f"{fmt(self.balance_cents)} due {self.due.isoformat()}"
        )

    def __repr__(self) -> str:
        return (
            f"Invoice(id={self.id!r}, customer={self.customer!r}, "
            f"balance_cents={self.balance_cents!r}, due={self.due!r})"
        )
