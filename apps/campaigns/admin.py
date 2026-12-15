from django.contrib import admin

from apps.campaigns.models import Campaign, MigrationRecord, Run, RunReview, Season


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "started_at", "is_active")
    list_filter = ("is_active",)


@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = ("title", "campaign", "start_date", "end_date", "is_active")
    list_filter = ("is_active",)


@admin.register(Run)
class RunAdmin(admin.ModelAdmin):
    list_display = ("title", "run_type", "status", "start_date", "end_date", "safe_mode_used")
    list_filter = ("run_type", "status", "safe_mode_used")


@admin.register(RunReview)
class RunReviewAdmin(admin.ModelAdmin):
    list_display = ("run", "completed_count", "migrated_count", "xp_earned", "shadow_points_earned")


@admin.register(MigrationRecord)
class MigrationRecordAdmin(admin.ModelAdmin):
    list_display = ("occurrence", "destination", "carry_count_at_migration", "created_at")
    list_filter = ("destination",)
