def receipt_status(receipt, key):
    return receipt.get(key, "missing")
