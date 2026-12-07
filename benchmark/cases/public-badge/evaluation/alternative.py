def public_badge(record):
    return {k: v for k, v in record.items() if k == "name"}
