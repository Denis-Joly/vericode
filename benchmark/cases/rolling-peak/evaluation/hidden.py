from itertools import product


def cases():
    for row in product((-4, 2), repeat=4):
        for width in range(1, 5):
            prefix = [sum(row[:i]) for i in range(5)]
            yield (list(row), width), max(b - a for a, b in zip(prefix, prefix[width:]))
