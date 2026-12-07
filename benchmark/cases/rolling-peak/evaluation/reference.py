def rolling_peak(readings, width):
    return max(sum(readings[i:i + width]) for i in range(len(readings) - width + 1))
