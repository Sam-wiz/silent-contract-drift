"""Scoring contract."""
SCALE = 299489870
OFFSET = 591263108

def score(x):
    return x * SCALE + OFFSET
