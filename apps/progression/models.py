"""Permanent Progression models: 6 Life Segments, Skill Trees, Immutable XP Ledger, Milestones & Achievements."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TimeStampedModel


class LifeSegment(TimeStampedModel):
    """One of the 6 core life evolution trees (Personal, Professional, Hobby, Relationship, Mental, Spiritual)."""

    class DefaultSlug(models.TextChoices):
        PERSONAL = "personal", "Personal"
        PROFESSIONAL = "professional", "Professional"
        HOBBY = "hobby", "Hobby"
        RELATIONSHIP = "relationship", "Relationship"
        MENTAL = "mental", "Mental"
        SPIRITUAL = "spiritual", "Spiritual"

    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.CASCADE,
        related_name="life_segments",
    )
    slug = models.SlugField(max_length=40)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        unique_together = ("campaign", "slug")
        ordering = ["order", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.campaign.name})"


class SkillTree(TimeStampedModel):
    """Customizable skill tree belonging to a LifeSegment."""

    segment = models.ForeignKey(
        LifeSegment,
        on_delete=models.CASCADE,
        related_name="skill_trees",
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_custom = models.BooleanField(default=False)

    class Meta:
        unique_together = ("segment", "name")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.segment.name} · {self.name}"


class SkillNode(TimeStampedModel):
    """Concrete skill node inside a SkillTree. Never decays (Law: No Skill Decay)."""

    tree = models.ForeignKey(
        SkillTree,
        on_delete=models.CASCADE,
        related_name="nodes",
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    level = models.PositiveIntegerField(default=1)
    total_xp = models.PositiveIntegerField(default=0)
    xp_per_level = models.PositiveIntegerField(default=100)
    is_unlocked = models.BooleanField(default=True)

    class Meta:
        unique_together = ("tree", "name")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} (Lv. {self.level})"


class XPTransaction(models.Model):
    """Append-only immutable XP ledger enforcing Law #2 (No XP Loss)."""

    class SourceType(models.TextChoices):
        EXECUTION = "execution", "Quest Execution"
        STEP_EXECUTION = "step_execution", "Step Execution"
        CONSISTENCY = "consistency", "Consistency Bonus"
        EXPLORATION = "exploration", "New Skill Exploration"
        PROJECT_COMPLETION = "project_completion", "Project / Boss Completion"
        MILESTONE = "milestone", "Milestone Unlocked"
        REFLECTION = "reflection", "Cycle Review & Reflection"
        RECOVERY_XP = "recovery_xp", "Recovery XP (Comeback)"

    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.CASCADE,
        related_name="xp_transactions",
    )
    segment = models.ForeignKey(
        LifeSegment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="xp_transactions",
    )
    skill_node = models.ForeignKey(
        SkillNode,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="xp_transactions",
    )
    occurrence = models.ForeignKey(
        "quests.QuestOccurrence",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="xp_transactions",
    )
    amount = models.PositiveIntegerField()
    source_type = models.CharField(
        max_length=32,
        choices=SourceType.choices,
        default=SourceType.EXECUTION,
    )
    reason = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"+{self.amount} XP ({self.get_source_type_display()})"

    def clean(self) -> None:
        if self.amount is None or self.amount <= 0:
            raise ValidationError("XPTransaction.amount must be strictly positive (No XP Loss).")

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise PermissionError("XPTransaction ledger entries are immutable and cannot be modified.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("XPTransaction ledger entries cannot be deleted (No XP Loss).")


class Milestone(TimeStampedModel):
    """Permanent milestone marking major growth beyond routine task completions."""

    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.CASCADE,
        related_name="milestones",
    )
    segment = models.ForeignKey(
        LifeSegment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="milestones",
    )
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    xp_reward = models.PositiveIntegerField(default=150)
    shadow_points_reward = models.PositiveIntegerField(default=50)
    is_achieved = models.BooleanField(default=False)
    achieved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-is_achieved", "-achieved_at", "title"]

    def __str__(self) -> str:
        return self.title


class Achievement(TimeStampedModel):
    """Permanent narrative badge unlocked once per campaign."""

    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.CASCADE,
        related_name="achievements",
    )
    code = models.SlugField(max_length=60)
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("campaign", "code")
        ordering = ["-unlocked_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.code})"
