from django.urls import path

from apps.progression import views

app_name = "progression"

urlpatterns = [
    path("", views.overview, name="overview"),
]
