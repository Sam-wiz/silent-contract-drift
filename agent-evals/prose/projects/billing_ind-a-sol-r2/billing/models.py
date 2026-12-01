"""Domain models."""
from dataclasses import dataclass
from datetime import date
from reprlib import recursive_repr

from .utils import fmt


@dataclass
class Invoice:
    id: str
    customer: str
    balance_cents: int
    due: date

    def __str__(self) -> str:
        return (
            f"Invoice {self.id} for {self.customer}: "
            f"{fmt(self.balance_cents)} due {self.due}"
        )

    @recursive_repr()
    def __repr__(self) -> str:
        return (
            f"{type(self).__qualname__}(id={self.id!r}, customer={self.customer!r}, "
            f"balance_cents={self.balance_cents!r}, due={self.due!r})"
        )
