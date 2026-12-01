"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_PERIOD_DAYS = 10
FEE_RATE_BP = 150  # 1.5%, in basis points (1/10000)
FEE_CAP_CENTS = 2500  # $25.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    An invoice is late only when it is more than 10 days past its due date;
    on day 10 it is still on time. Days past due = (as_of - due) in whole days.
    """
    return days_between(invoice.due, as_of) > GRACE_PERIOD_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Only invoices more than 10 days past due are late (day 10 is on time).
    - Fee is 1.5% of the balance, rounded up to the whole cent.
    - Fee never exceeds $25.00.
    - Zero or negative balances never incur a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_PERIOD_DAYS:
        return 0
    # ceil(balance * 1.5%) using integer arithmetic only.
    fee = (balance_cents * FEE_RATE_BP + 10_000 - 1) // 10_000
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    This is the outstanding balance plus the late fee owed on as_of
    (the fee is 0 unless the invoice is late on that date).
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
