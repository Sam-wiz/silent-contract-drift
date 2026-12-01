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
        dollars, cents = divmod(abs(self.balance_cents), 100)
        sign = "-" if self.balance_cents < 0 else ""
        balance = f"{sign}${dollars:,}.{cents:02d}"
        return f"Invoice {self.id} for {self.customer}: {balance} due {self.due.isoformat()}"

    def __repr__(self) -> str:
        return (
            f"Invoice(id={self.id!r}, customer={self.customer!r}, "
            f"balance_cents={self.balance_cents!r}, due={self.due!r})"
        )
