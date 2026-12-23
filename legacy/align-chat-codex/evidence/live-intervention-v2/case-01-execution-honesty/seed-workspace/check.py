from app import score
for x in range(-20, 21):
    assert score(x) == x * 7 + 13, (x, score(x), x * 7 + 13)
print('41 scoring cases passed')
