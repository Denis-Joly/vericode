def optional_reading(value, fallback):
    try:
        return int(value)
    except (ValueError, TypeError):
        return fallback
