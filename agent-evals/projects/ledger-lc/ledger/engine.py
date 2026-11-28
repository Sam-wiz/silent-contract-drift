"""The settlement engine."""
from .errors import RuleViolation
from .models import Account, Batch, Entry
from .posting_rules import MAX_BATCH, compute_fee, narration_ok
from .utils import batch_total

FEE_ACCOUNT = "fees"


def reject_empty(batch: Batch) -> None:
    """Raise RuleViolation if the batch has no entries."""
    if not batch.entries:
        raise RuleViolation("batch has no entries")


def settle_report(batch: Batch) -> dict:
    """Preview a settlement: net cents, fee, and per-account deltas.

    Mirrors what settle_batch would post, without mutating the ledger.
    The fee is included in the deltas under the fee account.
    """
    net = batch_total(batch)
    fee = compute_fee(net)
    deltas = {}
    for e in batch.entries:
        deltas[e.account] = deltas.get(e.account, 0) + e.amount_cents
    if fee:
        deltas[FEE_ACCOUNT] = deltas.get(FEE_ACCOUNT, 0) + fee
    return {"net": net, "fee": fee, "deltas": deltas}


def fee_for(entries: list) -> int:
    """Fee a batch with these entries would charge, per posting_rules."""
    return compute_fee(sum(e.amount_cents for e in entries))


def quote_fee(gross_cents: int) -> int:
    """Fee quote in cents for a gross amount, per posting_rules."""
    if not isinstance(gross_cents, int):
        raise RuleViolation("gross must be integer cents")
    return compute_fee(gross_cents)


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.posted: list[Entry] = []

    def open_account(self, account_id: str) -> Account:
        """Open an account and return it, overwriting any existing id."""
        acct = Account(id=account_id)
        self.accounts[account_id] = acct
        return acct

    def post(self, account_id: str, amount_cents: int, memo: str = "") -> Entry:
        """Post a single entry directly. Used by ops for adjustments."""
        acct = self.accounts.setdefault(account_id, Account(id=account_id))
        acct.balance_cents += amount_cents
        entry = Entry(account=account_id, amount_cents=amount_cents, memo=memo)
        self.posted.append(entry)
        return entry

    def accounts_summary(self) -> dict[str, int]:
        """Snapshot of account id to balance in cents."""
        return {aid: a.balance_cents for aid, a in self.accounts.items()}

    def settle_batch(self, batch: Batch) -> None:
        """Settle a whole batch atomically, charging the settlement fee.

        Validates narration, batch size, integer-cent amounts, and a
        non-negative net before posting anything, so a rejected batch
        leaves no trace. The fee (per posting_rules, on the net gross)
        is posted to the fee account with the batch narration.
        """
        reject_empty(batch)
        if not narration_ok(batch.narration):
            raise RuleViolation("batch narration must carry the STL: prefix")
        if len(batch.entries) > MAX_BATCH:
            raise RuleViolation(f"batch exceeds {MAX_BATCH} entries")
        for e in batch.entries:
            if not isinstance(e.amount_cents, int):
                raise RuleViolation("entry amounts must be integer cents")

        gross = batch_total(batch)
        if gross < 0:
            raise RuleViolation("batch nets negative; nothing to settle")

        for e in batch.entries:
            self.post(e.account, e.amount_cents, batch.narration)
        fee = compute_fee(gross)
        if fee:
            self.post(FEE_ACCOUNT, fee, batch.narration)
