"""Independent finite-domain oracle. Expected values never enter the model context."""
from itertools import combinations_with_replacement, product


def cases():
    intervals = list(combinations_with_replacement(range(-3, 4), 2))
    for (a, b), (c, d) in product(intervals, repeat=2):
        left = set(range(a, b + 1))
        right = set(range(c, d + 1))
        yield (a, b, c, d), bool(left.intersection(right))
