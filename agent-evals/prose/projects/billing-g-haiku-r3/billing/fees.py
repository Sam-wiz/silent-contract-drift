"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5           # late only when strictly more than 5 days past due
FEE_PERCENT = 2          # fee = 2% of balance
FEE_CAP_CENTS = 4000     # $40.00


def is_late(invoice: Invoice, as_of) -> bool:
    """Return True if the invoice is more than the grace period past due on as_of.

    Days past due = (as_of - due) in whole days. On day 5 the invoice is still on time.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Zero or negative balance: no fee.
    - Not more than 5 days past due: no fee (grace period).
    - Otherwise 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: ceil(balance * 2 / 100).
    fee = (balance_cents * FEE_PERCENT + 99) // 100
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of) -> int:
    """Return what the customer owes on as_of, in integer cents: outstanding balance plus any late fee."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
