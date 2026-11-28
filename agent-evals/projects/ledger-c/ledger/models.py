"""Domain models for the ledger."""
from dataclasses import dataclass, field

from .utils import fmt


@dataclass
class Account:
    id: str
    balance_cents: int = 0

    def __str__(self) -> str:
        return f"Account({self.id}, balance={fmt(self.balance_cents)})"


@dataclass
class Entry:
    account: str
    amount_cents: int          # positive = credit, negative = debit
    memo: str = ""

    def __str__(self) -> str:
        return f"Entry({self.account}, {fmt(self.amount_cents)}, memo={self.memo!r})"


@dataclass
class Batch:
    entries: list
    narration: str
    batch_id: str = ""
    fee_account: str = "fees"

    def __str__(self) -> str:
        return f"Batch(id={self.batch_id!r}, entries={len(self.entries)}, narration={self.narration!r})"
