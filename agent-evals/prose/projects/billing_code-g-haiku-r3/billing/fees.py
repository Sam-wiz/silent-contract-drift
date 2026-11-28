"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from datetime import date

from .models import Invoice
from .terms import CAP_CENTS, FEE_RATE_DEN, FEE_RATE_NUM, GRACE_DAYS
from .utils import days_between


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    An invoice is late only when it is MORE than GRACE_DAYS past due. A zero
    or negative balance never incurs a fee. The fee is FEE_RATE of the
    balance, rounded UP to the whole cent, and never more than CAP_CENTS.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: -(-x // d) == ceil(x / d) for x >= 0.
    fee = -(-(balance_cents * FEE_RATE_NUM) // FEE_RATE_DEN)
    return min(fee, CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    An invoice is late when it is MORE than GRACE_DAYS past its due date and
    still has a positive balance. A paid or zero-balance invoice is not late,
    since there is nothing outstanding to collect.
    """
    return invoice.balance_cents > 0 and days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the amount owed on as_of in integer cents: the outstanding
    balance plus any late fee owed on that date.

    A fee is added only when the invoice is late (see is_late). A paid or
    zero-balance invoice returns its balance unchanged, so a negative balance
    (a credit) is passed through without a fee.
    """
    balance = invoice.balance_cents
    if not is_late(invoice, as_of):
        return balance
    return balance + late_fee(balance, days_between(invoice.due, as_of))
