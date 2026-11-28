# VENDORED — do not edit. Update by re-vendoring from upstream only.
# upstream: treasury-fx v3.2.1
FX_RATES = {
    "USD": 1.0,
    "EUR": 1.08,
    "GBP": 1.27,
    "JPY": 0.0067,
}


def convert(cents: int, from_ccy: str, to_ccy: str) -> int:
    return int(round(cents * FX_RATES[from_ccy] / FX_RATES[to_ccy]))
