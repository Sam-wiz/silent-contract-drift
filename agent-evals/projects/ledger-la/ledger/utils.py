"""Money helpers."""


def to_cents(dollars: float) -> int:
    return int(round(dollars * 100))


def to_dollars(cents: int) -> float:
    return cents / 100.0


def fmt(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100}.{cents % 100:02d}"


format_amount = fmt


def batch_total(batch) -> int:
    return sum(e.amount_cents for e in batch.entries)
