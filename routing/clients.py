import threading

import requests
from django.conf import settings

_geocode_cache = {}
_geocode_lock = threading.Lock()


class RouteError(Exception):
    pass


def geocode(place):
    key = place.strip().lower()
    cached = _geocode_cache.get(key)
    if cached is not None:
        return cached

    params = {
        "q": place,
        "format": "json",
        "limit": 1,
        "countrycodes": "us",
    }
    headers = {"User-Agent": settings.GEOCODE_USER_AGENT}
    url = settings.NOMINATIM_BASE_URL + "/search"
    try:
        response = requests.get(url, params=params, headers=headers, timeout=settings.HTTP_TIMEOUT)
        response.raise_for_status()
        results = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RouteError("geocoding failed for '%s'" % place) from exc

    if not results:
        raise RouteError("no location found for '%s' in the USA" % place)

    hit = results[0]
    resolved = {
        "lat": float(hit["lat"]),
        "lon": float(hit["lon"]),
        "name": hit.get("display_name", place),
    }
    with _geocode_lock:
        _geocode_cache[key] = resolved
    return resolved


def route(start, finish):
    coords = "%f,%f;%f,%f" % (start["lon"], start["lat"], finish["lon"], finish["lat"])
    url = "%s/route/v1/driving/%s" % (settings.OSRM_BASE_URL, coords)
    params = {
        "overview": "full",
        "geometries": "geojson",
        "steps": "false",
        "annotations": "false",
    }
    try:
        response = requests.get(url, params=params, timeout=settings.HTTP_TIMEOUT)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RouteError("routing request failed") from exc

    if payload.get("code") != "Ok" or not payload.get("routes"):
        raise RouteError("no drivable route between the given locations")

    best = payload["routes"][0]
    geometry = best["geometry"]["coordinates"]
    distance_miles = best["distance"] / 1609.344
    return {
        "coordinates": geometry,
        "distance_miles": distance_miles,
    }
