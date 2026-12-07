import numpy as np
from django.conf import settings

from . import data

EARTH_RADIUS_MILES = 3958.7613
EPS = 1e-6


def _cumulative_distances(lat, lon):
    lat_r = np.radians(lat)
    lon_r = np.radians(lon)
    dlat = np.diff(lat_r)
    dlon = np.diff(lon_r)
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat_r[:-1]) * np.cos(lat_r[1:]) * np.sin(dlon / 2.0) ** 2
    seg = 2.0 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a))
    cum = np.concatenate(([0.0], np.cumsum(seg)))
    return cum


def _downsample(lat, lon, cum, spacing_miles=1.0):
    total = cum[-1]
    if total <= 0:
        return lat, lon, cum
    targets = np.arange(0.0, total, spacing_miles)
    idx = np.searchsorted(cum, targets)
    idx = np.unique(np.append(idx, len(cum) - 1))
    idx = idx[idx < len(cum)]
    return lat[idx], lon[idx], cum[idx]


def _haversine_matrix(slat, slon, rlat, rlon):
    slat_r = np.radians(slat)[:, None]
    slon_r = np.radians(slon)[:, None]
    rlat_r = np.radians(rlat)[None, :]
    rlon_r = np.radians(rlon)[None, :]
    dlat = rlat_r - slat_r
    dlon = rlon_r - slon_r
    a = np.sin(dlat / 2.0) ** 2 + np.cos(slat_r) * np.cos(rlat_r) * np.sin(dlon / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a))


def _nearby_stations(route_coords):
    stations = data.load_stations()
    if stations["lat"].size == 0:
        return []

    rlat = np.array([c[1] for c in route_coords], dtype=np.float64)
    rlon = np.array([c[0] for c in route_coords], dtype=np.float64)
    cum = _cumulative_distances(rlat, rlon)

    slat, slon, scum = _downsample(rlat, rlon, cum)

    corridor = settings.ROUTE_CORRIDOR_MILES
    mid_lat = float(np.mean(rlat))
    lat_pad = corridor / 69.0
    lon_pad = corridor / (69.0 * max(np.cos(np.radians(mid_lat)), 0.01))

    lat_all = stations["lat"]
    lon_all = stations["lon"]
    mask = (
        (lat_all >= rlat.min() - lat_pad)
        & (lat_all <= rlat.max() + lat_pad)
        & (lon_all >= rlon.min() - lon_pad)
        & (lon_all <= rlon.max() + lon_pad)
    )
    candidates = np.nonzero(mask)[0]
    if candidates.size == 0:
        return []

    distances = _haversine_matrix(lat_all[candidates], lon_all[candidates], slat, slon)
    nearest = np.argmin(distances, axis=1)
    min_dist = distances[np.arange(candidates.size), nearest]

    keep = min_dist <= corridor
    result = []
    for local_index, station_index in enumerate(candidates):
        if not keep[local_index]:
            continue
        result.append(
            {
                "position": float(scum[nearest[local_index]]),
                "price": float(stations["price"][station_index]),
                "lat": float(lat_all[station_index]),
                "lon": float(lon_all[station_index]),
                "name": stations["name"][station_index],
                "city": stations["city"][station_index],
                "state": stations["state"][station_index],
                "address": stations["address"][station_index],
            }
        )

    result.sort(key=lambda s: s["position"])
    return result


def _optimize(stations, total_distance):
    mpg = settings.MILES_PER_GALLON
    tank_range = settings.VEHICLE_RANGE_MILES

    origin = dict(stations[0])
    origin.update({"position": 0.0, "virtual": True, "label": "start"})
    nodes = [origin] + [dict(s, virtual=False) for s in stations]
    nodes.append({"position": total_distance, "price": 0.0, "virtual": True, "label": "destination"})
    nodes.sort(key=lambda s: s["position"])

    count = len(nodes)
    position = 0.0
    tank = 0.0
    index = 0
    purchases = []

    while position < total_distance - EPS:
        reachable = [
            j for j in range(index + 1, count) if nodes[j]["position"] <= position + tank_range + EPS
        ]
        if not reachable:
            return None

        current_price = nodes[index]["price"]
        cheaper = [j for j in reachable if nodes[j]["price"] < current_price - EPS]

        if cheaper:
            target = min(cheaper, key=lambda j: nodes[j]["position"])
            need = nodes[target]["position"] - position
            buy = max(0.0, need - tank)
        else:
            target = min(reachable, key=lambda j: nodes[j]["price"])
            buy = tank_range - tank

        remaining = total_distance - position
        buy = min(buy, max(0.0, remaining - tank))

        if buy > EPS:
            gallons = buy / mpg
            purchases.append(
                {
                    "node": nodes[index],
                    "gallons": gallons,
                    "cost": gallons * nodes[index]["price"],
                }
            )

        travelled = nodes[target]["position"] - position
        tank = tank + buy - travelled
        position = nodes[target]["position"]
        index = target

    return purchases


def plan_route(route):
    total_distance = route["distance_miles"]
    stations = _nearby_stations(route["coordinates"])

    total_gallons = total_distance / settings.MILES_PER_GALLON

    if not stations:
        return {
            "feasible": False,
            "reason": "no fuel stations found within the route corridor",
            "total_distance_miles": round(total_distance, 2),
            "total_gallons": round(total_gallons, 2),
            "total_cost": None,
            "fuel_stops": [],
        }

    purchases = _optimize(stations, total_distance)
    if purchases is None:
        return {
            "feasible": False,
            "reason": "route has a gap longer than the vehicle range between fuel stations",
            "total_distance_miles": round(total_distance, 2),
            "total_gallons": round(total_gallons, 2),
            "total_cost": None,
            "fuel_stops": [],
        }

    stops = []
    total_cost = 0.0
    for purchase in purchases:
        node = purchase["node"]
        total_cost += purchase["cost"]
        stops.append(
            {
                "name": node.get("name"),
                "address": node.get("address"),
                "city": node.get("city"),
                "state": node.get("state"),
                "latitude": round(node["lat"], 6),
                "longitude": round(node["lon"], 6),
                "distance_from_start_miles": round(node["position"], 1),
                "price_per_gallon": round(node["price"], 4),
                "gallons": round(purchase["gallons"], 2),
                "cost": round(purchase["cost"], 2),
            }
        )

    return {
        "feasible": True,
        "total_distance_miles": round(total_distance, 2),
        "total_gallons": round(total_gallons, 2),
        "total_cost": round(total_cost, 2),
        "fuel_stops": stops,
    }
