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
        cents = abs(self.balance_cents)
        balance = f"{sign}${cents // 100:,}.{cents % 100:02d}"
        return f"Invoice {self.id} for {self.customer}: {balance} due {self.due.isoformat()}"

    def __repr__(self) -> str:
        return (
            f"Invoice(id={self.id!r}, customer={self.customer!r}, "
            f"balance_cents={self.balance_cents!r}, due={self.due!r})"
        )
