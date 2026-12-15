"""Campaign, Season, Run, RunReview, and Quest Migration models."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


class Campaign(TimeStampedModel):
    """Top-level permanent life trajectory. Never resets when cycles end."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="campaigns",
    )
    name = models.CharField(max_length=150, default="Minha Campanha")
    description = models.TextField(blank=True)
    started_at = models.DateField(default=timezone.localdate)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-is_active", "-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.owner.get_username()})"


class Season(TimeStampedModel):
    """Optional ~90-day thematic narrative arc inside a Campaign."""

    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name="seasons",
    )
    title = models.CharField(max_length=150)
    theme = models.CharField(max_length=255, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    objectives = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self) -> str:
        return f"{self.title} ({self.start_date} -> {self.end_date})"


class Run(TimeStampedModel):
    """Execution cycle: Daily Run, Weekly Expedition, or Monthly Chapter."""

    class RunType(models.TextChoices):
        DAILY = "daily", "Daily Run"
        WEEKLY = "weekly", "Weekly Expedition"
        MONTHLY = "monthly", "Monthly Chapter"

    class Status(models.TextChoices):
        PREPARATION = "preparation", "Preparation"
        ACTIVE = "active", "Active Run"
        REVIEW = "review", "Extraction & Review"
        COMPLETED = "completed", "Completed"

    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name="runs",
    )
    season = models.ForeignKey(
        Season,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="runs",
    )
    parent_run = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="child_runs",
    )
    run_type = models.CharField(max_length=16, choices=RunType.choices, default=RunType.DAILY)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PREPARATION)
    title = models.CharField(max_length=150, blank=True)
    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(default=timezone.localdate)
    safe_mode_used = models.BooleanField(default=False)
    planned_main_limit = models.PositiveSmallIntegerField(default=3)
    planned_side_limit = models.PositiveSmallIntegerField(default=5)
    planned_optional_limit = models.PositiveSmallIntegerField(default=3)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-start_date", "-created_at"]

    def __str__(self) -> str:
        label = self.title or f"{self.get_run_type_display()} ({self.start_date})"
        return f"{label} [{self.get_status_display()}]"


class RunReview(TimeStampedModel):
    """Extraction & Review snapshot recorded when closing a Run."""

    run = models.OneToOneField(
        Run,
        on_delete=models.CASCADE,
        related_name="review",
    )
    summary = models.TextField(blank=True)
    wins = models.TextField(blank=True)
    lessons_learned = models.TextField(blank=True)
    completed_count = models.PositiveIntegerField(default=0)
    migrated_count = models.PositiveIntegerField(default=0)
    xp_earned = models.PositiveIntegerField(default=0)
    shadow_points_earned = models.PositiveIntegerField(default=0)
    exported_markdown_path = models.CharField(max_length=255, blank=True)

    def __str__(self) -> str:
        return f"Review: {self.run}"


class MigrationRecord(TimeStampedModel):
    """Audit trail of how incomplete quests were triaged at Run Extraction."""

    class Destination(models.TextChoices):
        CARRY_FORWARD = "carry_forward", "Carry Forward"
        BACKLOG = "backlog", "Backlog"
        SOMEDAY = "someday", "Someday"
        REASSESS = "reassess", "Reassess"
        CANCELLED = "cancelled", "Cancelled"

    review = models.ForeignKey(
        RunReview,
        on_delete=models.CASCADE,
        related_name="migrations",
    )
    occurrence = models.ForeignKey(
        "quests.QuestOccurrence",
        on_delete=models.CASCADE,
        related_name="migration_records",
    )
    destination = models.CharField(max_length=20, choices=Destination.choices)
    carry_count_at_migration = models.PositiveSmallIntegerField(default=0)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.occurrence} -> {self.get_destination_display()}"
