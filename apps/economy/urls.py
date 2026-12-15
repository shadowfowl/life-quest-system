from django.urls import path

from apps.economy import views

app_name = "economy"

urlpatterns = [
    path("", views.overview, name="overview"),
]
