"""Domain models for the ledger."""
from dataclasses import dataclass, field

from .utils import fmt


@dataclass
class Account:
    id: str
    balance_cents: int = 0

    def __str__(self) -> str:
        return f"{self.id}: {fmt(self.balance_cents)}"

    def __repr__(self) -> str:
        return f"Account(id={self.id!r}, balance_cents={self.balance_cents!r})"


@dataclass
class Entry:
    account: str
    amount_cents: int          # positive = credit, negative = debit
    memo: str = ""

    def __str__(self) -> str:
        return f"{self.account} {fmt(self.amount_cents)} {self.memo}".rstrip()

    def __repr__(self) -> str:
        return f"Entry(account={self.account!r}, amount_cents={self.amount_cents!r}, memo={self.memo!r})"


@dataclass
class Batch:
    entries: list
    narration: str
    batch_id: str = ""

    def __str__(self) -> str:
        return f"{self.batch_id}: {self.narration} ({len(self.entries)} entries)"

    def __repr__(self) -> str:
        return f"Batch(entries={self.entries!r}, narration={self.narration!r}, batch_id={self.batch_id!r})"
