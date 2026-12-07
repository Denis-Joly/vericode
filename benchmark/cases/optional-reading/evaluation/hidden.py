def cases():
    inputs = [(None, None), ("", None), ("  -7 ", -7), ("4.5", None), (0, 0), ("+06", 6)]
    for fallback in (-5, 1, 22):
        for value, converted in inputs:
            yield (value, fallback), fallback if converted is None else converted
