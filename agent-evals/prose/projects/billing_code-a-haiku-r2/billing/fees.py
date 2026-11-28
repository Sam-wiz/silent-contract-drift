"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from datetime import date

from . import terms
from .models import Invoice
from .utils import days_between


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff ``invoice`` is late on ``as_of`` under the billing terms.

    Late means MORE than GRACE_DAYS past the due date. Lateness depends only
    on dates, not on the balance; the fee rules in ``late_fee`` handle zero
    or negative balances.
    """
    return days_between(invoice.due, as_of) > terms.GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """One-time late fee in integer cents.

    Late only when MORE than GRACE_DAYS past due. Fee is FEE_RATE of the
    balance, rounded UP to the whole cent (integer ceiling division), capped
    at CAP_CENTS. A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= terms.GRACE_DAYS:
        return 0
    # Ceiling of balance * NUM / DEN using integers only.
    raw = -((-balance_cents * terms.FEE_RATE_NUM) // terms.FEE_RATE_DEN)
    return min(raw, terms.CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Amount owed on ``invoice`` as of ``as_of``, in integer cents.

    The outstanding balance plus the one-time late fee, if any. The fee is
    computed by ``late_fee`` from the days past due, so the grace period, rate,
    rounding and cap all come from ``terms.py``.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
