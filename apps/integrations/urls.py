from django.urls import path

from apps.integrations import views

app_name = "integrations"

urlpatterns = [
    path("", views.hub, name="hub"),
    path("api/home-zones/", views.home_zones_api, name="home_zones_api"),
]
