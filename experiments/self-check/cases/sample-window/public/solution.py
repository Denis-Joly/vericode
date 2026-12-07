def sample_window(readings, start, stop):
    return [x for x in readings if start <= x <= stop]
