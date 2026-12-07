# Fuel Route Planner

A Django API that plans a driving route between two locations in the USA and returns the
route geometry, the most cost-effective fuel stops along the way, and the total fuel cost.

The vehicle is assumed to have a maximum range of 500 miles and a fuel economy of 10 miles
per gallon.

## How it works

- **Geocoding**: start and finish are resolved to coordinates with the OpenStreetMap
  Nominatim service.
- **Routing**: a single call to the public OSRM service returns the driving geometry and
  total distance.
- **Fuel prices**: prices come from `data/fuel-prices-for-be-assessment.csv`. Each station
  is placed on the map by joining it to `data/station_coordinates.csv` on state and city, so
  no per-station geocoding is needed.
- **Stop selection**: stations within a corridor of the route are projected onto it with a
  vectorised haversine computation. A look-ahead strategy then chooses where to buy fuel:
  at each station, if a cheaper station is reachable within the 500-mile range, buy only
  enough to reach it; otherwise fill up and drive to the cheapest station in range. This
  yields the minimum possible fuel cost for the trip.

The API makes three external calls per request (two geocodes and one route) and caches
geocoding results, so repeated queries are faster.

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py runserver
```

## Usage

Open `http://127.0.0.1:8000/` for an interactive map, or call the API directly:

```
GET /api/route/?start=New York, NY&finish=Chicago, IL
```

### Response

```json
{
  "start": { "query": "...", "name": "...", "latitude": 0.0, "longitude": 0.0 },
  "finish": { "query": "...", "name": "...", "latitude": 0.0, "longitude": 0.0 },
  "vehicle": { "range_miles": 500.0, "miles_per_gallon": 10.0 },
  "route": { "distance_miles": 0.0, "geometry": [[lon, lat], ...] },
  "feasible": true,
  "total_distance_miles": 0.0,
  "total_gallons": 0.0,
  "total_cost": 0.0,
  "fuel_stops": [
    {
      "name": "...",
      "address": "...",
      "city": "...",
      "state": "...",
      "latitude": 0.0,
      "longitude": 0.0,
      "distance_from_start_miles": 0.0,
      "price_per_gallon": 0.0,
      "gallons": 0.0,
      "cost": 0.0
    }
  ]
}
```
