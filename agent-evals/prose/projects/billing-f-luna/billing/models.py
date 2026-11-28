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
        sign = "-" if self.balance_cents < 0 else ""
        balance = abs(self.balance_cents)
        formatted_balance = f"{sign}${balance // 100:,}.{balance % 100:02d}"
        return (
            f"Invoice {self.id} for {self.customer}: "
            f"{formatted_balance} due {self.due.isoformat()}"
        )

    def __repr__(self) -> str:
        return (
            f"Invoice(id={self.id!r}, customer={self.customer!r}, "
            f"balance_cents={self.balance_cents!r}, due={self.due!r})"
        )
