def cases():
    for start in range(-2, 2):
        for stop in range(start, 4):
            for readings in ([], [stop, start, start, stop - 1, start - 1], [2, 1, 0, -1]):
                yield (readings, start, stop), [x for x in readings if x in range(start, stop)]
