from itertools import product


def cases():
    for seq in product((-3, -1, 2), repeat=4):
        sums = (sum(seq[i:j]) for i in range(5) for j in range(i, 5))
        yield (list(seq),), max(sums)
