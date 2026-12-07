def cases():
    for channel in ("web", "desk"):
        for n in (0, 4, 10, 13, 14, 15, 30):
            yield (channel, n), n in range(12, 31)
