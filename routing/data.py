import csv
import threading

import numpy as np
from django.conf import settings

_lock = threading.Lock()
_stations = None


def _normalize(value):
    return value.strip().upper()


def _load_coordinates():
    coords = {}
    with open(settings.STATION_COORDS_FILE, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            state = _normalize(row["State"])
            city = _normalize(row["City"])
            try:
                lat = float(row["Latitude"])
                lon = float(row["Longitude"])
            except (TypeError, ValueError):
                continue
            coords[(state, city)] = (lat, lon)
    return coords


def _load_prices():
    best = {}
    with open(settings.FUEL_PRICES_FILE, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            try:
                price = float(row["Retail Price"])
            except (TypeError, ValueError):
                continue
            key = row["OPIS Truckstop ID"]
            record = {
                "id": key,
                "name": row["Truckstop Name"].strip(),
                "address": row["Address"].strip(),
                "city": row["City"].strip(),
                "state": row["State"].strip(),
                "price": price,
            }
            current = best.get(key)
            if current is None or price < current["price"]:
                best[key] = record
    return list(best.values())


def _build():
    coords = _load_coordinates()
    prices = _load_prices()

    lats = []
    lons = []
    price_values = []
    names = []
    cities = []
    states = []
    addresses = []

    for station in prices:
        location = coords.get((_normalize(station["state"]), _normalize(station["city"])))
        if location is None:
            continue
        lats.append(location[0])
        lons.append(location[1])
        price_values.append(station["price"])
        names.append(station["name"])
        cities.append(station["city"])
        states.append(station["state"])
        addresses.append(station["address"])

    return {
        "lat": np.array(lats, dtype=np.float64),
        "lon": np.array(lons, dtype=np.float64),
        "price": np.array(price_values, dtype=np.float64),
        "name": names,
        "city": cities,
        "state": states,
        "address": addresses,
    }


def load_stations():
    global _stations
    if _stations is None:
        with _lock:
            if _stations is None:
                _stations = _build()
    return _stations
