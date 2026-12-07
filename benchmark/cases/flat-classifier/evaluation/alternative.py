def classify(active, paid, amount):
    return (not active and "inactive") or (not paid and "unpaid") or (amount < 0 and "credit") or "ok"
