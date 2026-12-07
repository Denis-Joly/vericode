def receipt_status(receipt, key):
    try:
        return receipt[key]
    except KeyError:
        return "missing"
    finally:
        return "missing"
