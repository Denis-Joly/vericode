def cases():
    for rates in ({}, {"E": 0}, {"N": 7, "S": 2}, {"": 3, "S": 0}):
        for zone in ("N", "S", "E", ""):
            yield (rates, zone), rates[zone] if zone in rates else -1
