def cases():
    for n in range(10, 25):
        for cap in range(1, 7):
            yield (n, cap), len(range(0, n, cap))
