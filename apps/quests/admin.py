from django.contrib import admin

from apps.quests.models import ExecutionSession, Quest, QuestOccurrence, QuestStep


class QuestStepInline(admin.TabularInline):
    model = QuestStep
    extra = 0


@admin.register(Quest)
class QuestAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "quest_type",
        "slot_tier",
        "segment",
        "xp_reward",
        "shadow_points_reward",
        "home_zone",
        "is_active",
    )
    list_filter = ("quest_type", "slot_tier", "is_active", "home_zone")
    search_fields = ("title", "description", "home_zone")


@admin.register(QuestOccurrence)
class QuestOccurrenceAdmin(admin.ModelAdmin):
    list_display = ("quest", "run", "status", "carry_forward_count", "actual_seconds", "xp_awarded")
    list_filter = ("status", "xp_awarded")
    inlines = [QuestStepInline]


@admin.register(ExecutionSession)
class ExecutionSessionAdmin(admin.ModelAdmin):
    list_display = ("occurrence", "step", "started_at", "duration_seconds", "outcome")
    list_filter = ("outcome",)
