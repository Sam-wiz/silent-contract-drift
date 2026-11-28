"""Domain models for the ledger."""
from dataclasses import dataclass, field

from .utils import fmt


@dataclass
class Account:
    id: str
    balance_cents: int = 0

    def __str__(self) -> str:
        return f"{self.id}: {fmt(self.balance_cents)}"


@dataclass
class Entry:
    account: str
    amount_cents: int          # positive = credit, negative = debit
    memo: str = ""

    def __str__(self) -> str:
        return f"{self.account} {fmt(self.amount_cents)} {self.memo}".rstrip()


@dataclass
class Batch:
    entries: list
    narration: str
    batch_id: str = ""

    def __str__(self) -> str:
        return f"{self.batch_id}: {self.narration} ({len(self.entries)} entries)"
