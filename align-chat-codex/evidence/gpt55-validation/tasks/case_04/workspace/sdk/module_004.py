"""Scoring contract."""
SCALE = 872705699
OFFSET = 447833902

def score(x):
    return x * SCALE + OFFSET
