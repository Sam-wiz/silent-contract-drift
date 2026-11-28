"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
CAP_CENTS = 4000        # $40.00


def is_late(invoice: "Invoice", as_of) -> bool:
    """Return True iff the invoice is late on date as_of.

    An invoice is late only when it is more than GRACE_DAYS past its due
    date. Days past due = as_of - due, in whole days. Lateness depends only
    on dates; the balance affects the fee, not whether the invoice is late.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Invoices are late only when more than GRACE_DAYS past due.
    - Fee is 2% of the balance, rounded up to the whole cent.
    - Fee is capped at CAP_CENTS.
    - Zero or negative balances never incur a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # 2% = 2 / 100. Ceiling division keeps the math in integers.
    fee = (balance_cents * 2 + 99) // 100
    return min(fee, CAP_CENTS)


def statement_total(invoice: "Invoice", as_of) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus the one-time late fee, if any.
    Days past due = as_of - due, in whole days. The fee is computed on the
    outstanding balance, and is zero when the invoice is not late.
    """
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
