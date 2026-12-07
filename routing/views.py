from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from . import clients
from .planner import plan_route


@require_GET
def index(request):
    return render(request, "index.html")


@require_GET
def route_api(request):
    start = request.GET.get("start", "").strip()
    finish = request.GET.get("finish", "").strip()

    if not start or not finish:
        return JsonResponse(
            {"error": "both 'start' and 'finish' query parameters are required"}, status=400
        )

    try:
        origin = clients.geocode(start)
        destination = clients.geocode(finish)
        route = clients.route(origin, destination)
    except clients.RouteError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    plan = plan_route(route)

    response = {
        "start": {
            "query": start,
            "name": origin["name"],
            "latitude": origin["lat"],
            "longitude": origin["lon"],
        },
        "finish": {
            "query": finish,
            "name": destination["name"],
            "latitude": destination["lat"],
            "longitude": destination["lon"],
        },
        "vehicle": {
            "range_miles": settings.VEHICLE_RANGE_MILES,
            "miles_per_gallon": settings.MILES_PER_GALLON,
        },
        "route": {
            "distance_miles": round(route["distance_miles"], 2),
            "geometry": route["coordinates"],
        },
    }
    response.update(plan)
    return JsonResponse(response)
