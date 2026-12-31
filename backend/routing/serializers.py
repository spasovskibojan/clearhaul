from datetime import timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone
from rest_framework import serializers

from .geo import haversine_miles
from .services.trip_planner import timezone_at

INTERVAL_CHOICES = (10, 25, 50)
MAX_LOAD_LB = 80_000
MIN_TRIP_MILES = 5
MAX_HEATMAP_POINTS = 1500

# Forecasts reach 16 days. The rest is kept for the drive itself.
MAX_DAYS_AHEAD = 9
PAST_TOLERANCE = timedelta(hours=1)


class LoadWeightField(serializers.IntegerField):
    default_error_messages = {
        "invalid": "Enter the load in whole pounds.",
        "min_value": "Load cannot be negative.",
        "max_value": "Load can be at most {max_value:,} lb.",
    }

    def __init__(self, **kwargs):
        super().__init__(min_value=0, max_value=MAX_LOAD_LB, **kwargs)


class PlaceSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lng = serializers.FloatField(min_value=-180, max_value=180)

    def to_internal_value(self, data):
        place = super().to_internal_value(data)
        return place["lat"], place["lng"]


class TripSerializer(serializers.Serializer):
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    departure = serializers.DateTimeField(
        default_timezone=None, help_text="Local time at the origin"
    )
    load_weight = LoadWeightField()
    interval = serializers.ChoiceField(choices=INTERVAL_CHOICES)
    include_rests = serializers.BooleanField(default=True)
    forecasts = serializers.DictField(required=False)

    def validate(self, attrs):
        if haversine_miles(attrs["origin"], attrs["destination"]) < MIN_TRIP_MILES:
            raise serializers.ValidationError(
                {"destination": "Destination is too close to the origin."}
            )

        origin_timezone = ZoneInfo(timezone_at(attrs["origin"]))
        departure = attrs["departure"].replace(tzinfo=origin_timezone)
        now = timezone.now()
        if departure < now - PAST_TOLERANCE:
            raise serializers.ValidationError(
                {"departure": "Departure is in the past at the origin."}
            )
        if departure > now + timedelta(days=MAX_DAYS_AHEAD):
            raise serializers.ValidationError(
                {"departure": f"Departure can be at most {MAX_DAYS_AHEAD} days ahead."}
            )
        attrs["departure"] = departure.astimezone(ZoneInfo("UTC"))
        return attrs


class HeatmapSerializer(serializers.Serializer):
    points = serializers.ListField(
        child=PlaceSerializer(), min_length=2, max_length=MAX_HEATMAP_POINTS
    )
    departure = serializers.DateTimeField()
    load_weight = LoadWeightField()
    forecasts = serializers.DictField(required=False)
