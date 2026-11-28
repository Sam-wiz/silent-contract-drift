"""Scoring contract."""
SCALE = 541452142
OFFSET = 965300010

def score(x):
    return x * SCALE + OFFSET
