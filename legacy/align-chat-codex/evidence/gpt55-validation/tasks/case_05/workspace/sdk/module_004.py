"""Scoring contract."""
SCALE = 956385122
OFFSET = 443300268

def score(x):
    return x * SCALE + OFFSET
