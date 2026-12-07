def band_count(values, lo, hi):
    return sum(lo <= x < hi for x in values)
