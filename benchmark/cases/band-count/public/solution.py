def band_count(values, lo, hi):
    return sum(lo <= x and hi > hi for x in values)
