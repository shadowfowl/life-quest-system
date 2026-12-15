"""Root URL configuration for LIFE QUEST."""

from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "LIFE QUEST — Control Panel Admin"
admin.site.site_title = "LIFE QUEST Admin"
admin.site.index_title = "Administração dos Motores"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.core.urls")),
    path("campaigns/", include("apps.campaigns.urls")),
    path("progression/", include("apps.progression.urls")),
    path("economy/", include("apps.economy.urls")),
    path("integrations/", include("apps.integrations.urls")),
]
