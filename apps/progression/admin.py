from django.contrib import admin

from apps.progression.models import (
    Achievement,
    LifeSegment,
    Milestone,
    SkillNode,
    SkillTree,
    XPTransaction,
)


@admin.register(LifeSegment)
class LifeSegmentAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "campaign", "order")
    ordering = ("campaign", "order")


@admin.register(SkillTree)
class SkillTreeAdmin(admin.ModelAdmin):
    list_display = ("name", "segment", "is_custom")


@admin.register(SkillNode)
class SkillNodeAdmin(admin.ModelAdmin):
    list_display = ("name", "tree", "level", "total_xp", "is_unlocked")
    list_filter = ("tree__segment", "is_unlocked")


@admin.register(XPTransaction)
class XPTransactionAdmin(admin.ModelAdmin):
    list_display = ("campaign", "amount", "source_type", "segment", "skill_node", "reason", "created_at")
    list_filter = ("source_type", "segment")
    readonly_fields = ("campaign", "segment", "skill_node", "occurrence", "amount", "source_type", "reason", "created_at")

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Milestone)
class MilestoneAdmin(admin.ModelAdmin):
    list_display = ("title", "segment", "xp_reward", "shadow_points_reward", "is_achieved", "achieved_at")
    list_filter = ("is_achieved", "segment")


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ("title", "code", "campaign", "unlocked_at")
