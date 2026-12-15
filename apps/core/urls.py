from django.contrib.auth import views as auth_views
from django.urls import path

from apps.core import views

app_name = "core"

urlpatterns = [
    path("health/", views.healthcheck, name="health"),
    path("login/", auth_views.LoginView.as_view(template_name="core/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("features/<slug:flag_name>/toggle/", views.toggle_feature_flag, name="toggle_feature"),
]
