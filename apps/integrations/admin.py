from django.contrib import admin

from apps.integrations.models import ExternalEvent, IntegrationConnection


@admin.register(IntegrationConnection)
class IntegrationConnectionAdmin(admin.ModelAdmin):
    list_display = ("name", "provider", "campaign", "is_enabled", "last_status", "last_synced_at")
    list_filter = ("provider", "is_enabled")


@admin.register(ExternalEvent)
class ExternalEventAdmin(admin.ModelAdmin):
    list_display = ("connection", "event_type", "external_id", "processed", "created_at")
    list_filter = ("processed", "connection__provider")
