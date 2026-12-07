def classify(active, paid, amount):
    if not active:
        return "inactive"
    if not paid:
        return "unpaid"
    return "credit" if amount < 0 else "ok"
