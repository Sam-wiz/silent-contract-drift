"""The settlement engine."""
from .errors import RuleViolation
from .models import Account, Batch, Entry
from .posting_rules import MAX_BATCH, NARRATION_PREFIX, compute_fee, narration_ok


def quote_fee(gross_cents: int) -> int:
    """Quote the settlement fee for a gross amount, per posting_rules."""
    if not isinstance(gross_cents, int):
        raise RuleViolation("amounts must be integer cents")
    return compute_fee(gross_cents)


class Ledger:
    def __init__(self):
        self.accounts = {}
        self.posted = []

    def open_account(self, account_id: str) -> Account:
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

    def settle_batch(self, batch):
        """Settle a whole batch atomically, charging the settlement fee.

        Validates against posting_rules before touching any account, so a
        rejected batch leaves no partial state. Returns the fee in cents.
        """
        if not narration_ok(batch.narration):
            raise RuleViolation(f"narration must start with {NARRATION_PREFIX!r}")
        if len(batch.entries) > MAX_BATCH:
            raise RuleViolation(f"batch exceeds {MAX_BATCH} entries")
        if any(not isinstance(e.amount_cents, int) for e in batch.entries):
            raise RuleViolation("amounts must be integer cents")
        gross = sum(e.amount_cents for e in batch.entries if e.amount_cents > 0)
        fee = compute_fee(gross)
        for e in batch.entries:
            self.post(e.account, e.amount_cents, e.memo)
        if fee:
            fee_account = getattr(batch, "fee_account", "fees")
            self.post(fee_account, -fee, f"settlement fee {batch.batch_id}".rstrip())
        return fee
