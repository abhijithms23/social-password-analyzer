from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("analyzer/", views.analyzer, name="analyzer"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("api/health/", views.health, name="health"),
    path("api/platforms/", views.platforms, name="platforms"),
    path("api/analytics/", views.record_analysis, name="record-analysis"),
    path("api/stats/", views.stats, name="stats"),
]
