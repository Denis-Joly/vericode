def classify(active, paid, amount):
    if active:
        if paid:
            if amount < 0:
                return "credit"
            return "ok"
        return "unpaid"
    return "inactive"
