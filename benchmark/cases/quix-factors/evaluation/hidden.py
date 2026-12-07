def cases():
    for value in range(2, 80):
        if value in (11, 15):
            continue
        remainder = value
        factors = []
        for divisor in range(2, value + 1):
            while remainder % divisor == 0:
                factors.append(divisor)
                remainder //= divisor
        yield (value,), factors
