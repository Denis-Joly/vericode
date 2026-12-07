def cases():
    for lo in range(-3, 3):
        for hi in range(lo, 5):
            values = [hi, lo, 0, lo - 1, hi - 1]
            yield (values, lo, hi), sum(x in range(lo, hi) for x in values)
