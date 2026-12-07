from itertools import product


def cases():
    for active, paid, amount in product((False, True), (False, True), (-7, 1, 17)):
        table = {(False, False): "inactive", (False, True): "inactive", (True, False): "unpaid",
                 (True, True): "credit" if amount < 0 else "ok"}
        yield (active, paid, amount), table[active, paid]
