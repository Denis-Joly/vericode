def cases():
    for earlier in range(-2, 6):
        for later in range(-2, 6):
            yield (earlier, later), max(0, later - earlier)
