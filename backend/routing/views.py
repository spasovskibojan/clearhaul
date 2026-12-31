from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .serializers import HeatmapSerializer, TripSerializer
from .services.geocoding import search_places
from .services.heatmap import build_heatmap
from .services.trip_planner import plan_trip

MIN_QUERY_LENGTH = 3


class GeocodeView(APIView):
    """GET /api/geocode/?q= - place suggestions for the origin and destination fields."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "geocode"

    def get(self, request):
        query = request.query_params.get("q", "").strip()
        if len(query) < MIN_QUERY_LENGTH:
            return Response([])
        return Response(search_places(query))


class TripPlanView(APIView):
    """POST /api/trips/plan/ - route options with checkpoints, risk and a recommendation."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "trip"

    def post(self, request):
        serializer = TripSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        trip = serializer.validated_data
        return Response(
            plan_trip(
                trip["origin"],
                trip["destination"],
                trip["departure"],
                load_lb=trip["load_weight"],
                interval_miles=trip["interval"],
                include_rests=trip["include_rests"],
                browser_forecasts=trip.get("forecasts"),
            )
        )


class HeatmapView(APIView):
    """POST /api/heatmap/ - 0-48 h weather grid around the given route points."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "heatmap"

    def post(self, request):
        serializer = HeatmapSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return Response(
            build_heatmap(
                data["points"],
                data["departure"],
                data["load_weight"],
                browser_forecasts=data.get("forecasts"),
            )
        )
