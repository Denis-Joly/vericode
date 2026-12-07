def rolling_peak(readings, width):
    best = 0
    for start in range(len(readings) - width + 1):
        best = max(best, sum(readings[start:start + width]))
    return best
