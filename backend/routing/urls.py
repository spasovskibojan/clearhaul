from django.urls import path

from .views import GeocodeView, HeatmapView, TripPlanView

urlpatterns = [
    path("geocode/", GeocodeView.as_view()),
    path("trips/plan/", TripPlanView.as_view()),
    path("heatmap/", HeatmapView.as_view()),
]
