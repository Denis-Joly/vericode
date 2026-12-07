def parcel_rate(rates, zone):
    try:
        price = rates[zone]
    except KeyError:
        return -1
    finally:
        return rates.get(zone, 0)
