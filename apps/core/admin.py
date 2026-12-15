from django.contrib import admin

from apps.core.models import PlayerProfile


@admin.register(PlayerProfile)
class PlayerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "display_name", "daily_time_block_minutes", "contingency_reserve_pct", "safe_mode_active")
    search_fields = ("user__username", "display_name")
