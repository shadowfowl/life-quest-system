"""Quest Engine models: Quest identity, QuestOccurrence, QuestStep, and ExecutionSession."""

from __future__ import annotations

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import TimeStampedModel


class Quest(TimeStampedModel):
    """Permanent identity of an Objective, Routine, Boss, or Recovery Quest."""

    class QuestType(models.TextChoices):
        OBJECTIVE = "objective", "Objective Quest"
        ROUTINE = "routine", "Routine Quest"
        BOSS = "boss", "Boss Quest"
        RECOVERY = "recovery", "Recovery Mission"

    class SlotTier(models.TextChoices):
        MAIN = "main", "Main Quest"
        SIDE = "side", "Side Quest"
        OPTIONAL = "optional", "Optional Quest"

    class XPAwardMode(models.TextChoices):
        ON_COMPLETE = "on_complete", "Ao concluir a missão inteira"
        PER_STEP = "per_step", "Por etapa concluída"

    class EffortLevel(models.TextChoices):
        LOW = "low", "Baixo"
        MEDIUM = "medium", "Médio"
        HIGH = "high", "Alto"

    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.CASCADE,
        related_name="quests",
    )
    segment = models.ForeignKey(
        "progression.LifeSegment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quests",
    )
    skill_node = models.ForeignKey(
        "progression.SkillNode",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quests",
    )
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    quest_type = models.CharField(
        max_length=16,
        choices=QuestType.choices,
        default=QuestType.OBJECTIVE,
    )
    slot_tier = models.CharField(
        max_length=16,
        choices=SlotTier.choices,
        default=SlotTier.SIDE,
    )
    estimated_minutes = models.PositiveIntegerField(default=30)
    xp_reward = models.PositiveIntegerField(default=15)
    xp_award_mode = models.CharField(
        max_length=16,
        choices=XPAwardMode.choices,
        default=XPAwardMode.ON_COMPLETE,
    )
    shadow_points_reward = models.PositiveIntegerField(default=10)
    vault_split_pct = models.PositiveSmallIntegerField(
        default=60,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Percentual dos Shadow Points destinado ao Permanent Vault (restante vai para Cycle Wallet).",
    )
    recurrence_target_count = models.PositiveSmallIntegerField(null=True, blank=True)
    recurrence_window_days = models.PositiveSmallIntegerField(null=True, blank=True)
    energy_cost = models.CharField(
        max_length=12,
        choices=EffortLevel.choices,
        default=EffortLevel.MEDIUM,
    )
    focus_required = models.CharField(
        max_length=12,
        choices=EffortLevel.choices,
        default=EffortLevel.MEDIUM,
    )
    # Home Assistant readiness: links domestic routines to physical rooms/zones (e.g., sala, quarto)
    home_zone = models.SlugField(
        max_length=50,
        blank=True,
        help_text="Zona doméstica opcional para visualizador futuro no Home Assistant (ex.: sala, quarto).",
    )
    is_active = models.BooleanField(default=True)
    archived = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} [{self.get_quest_type_display()}]"


class QuestOccurrence(TimeStampedModel):
    """Specific instance of a Quest inside a Run or Trigger window (Quest != Occurrence)."""

    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        AVAILABLE = "available", "Available"
        IN_PROGRESS = "in_progress", "In Progress"
        PAUSED = "paused", "Paused"
        COMPLETED = "completed", "Completed"
        SKIPPED = "skipped", "Skipped"
        CARRIED_FORWARD = "carried_forward", "Carried Forward"
        CANCELLED = "cancelled", "Cancelled"

    quest = models.ForeignKey(
        Quest,
        on_delete=models.CASCADE,
        related_name="occurrences",
    )
    run = models.ForeignKey(
        "campaigns.Run",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="occurrences",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PLANNED,
    )
    due_at = models.DateTimeField(null=True, blank=True)
    valid_until = models.DateTimeField(null=True, blank=True)
    carry_forward_count = models.PositiveSmallIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    actual_seconds = models.PositiveIntegerField(default=0)
    xp_awarded = models.BooleanField(default=False)
    shadow_points_awarded = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.quest.title} ({self.get_status_display()})"

    @property
    def needs_stagnation_review(self) -> bool:
        """Signals anti-stagnation prompt after 3 consecutive carry-forwards."""
        return self.carry_forward_count >= 3

    @property
    def actual_minutes(self) -> int:
        return self.actual_seconds // 60


class QuestStep(TimeStampedModel):
    """Independent step inside a QuestOccurrence for partial/step-based execution."""

    occurrence = models.ForeignKey(
        QuestOccurrence,
        on_delete=models.CASCADE,
        related_name="steps",
    )
    title = models.CharField(max_length=180)
    order = models.PositiveSmallIntegerField(default=0)
    estimated_minutes = models.PositiveIntegerField(default=10)
    xp_reward = models.PositiveIntegerField(default=5)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    xp_awarded = models.BooleanField(default=False)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self) -> str:
        mark = "✓" if self.is_completed else "○"
        return f"{mark} {self.title}"


class ExecutionSession(TimeStampedModel):
    """Measured real execution time slice (Quest Timer)."""

    class Outcome(models.TextChoices):
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        PARTIAL = "partial", "Partial"
        INTERRUPTED = "interrupted", "Interrupted"

    occurrence = models.ForeignKey(
        QuestOccurrence,
        on_delete=models.CASCADE,
        related_name="sessions",
    )
    step = models.ForeignKey(
        QuestStep,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sessions",
    )
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.PositiveIntegerField(default=0)
    outcome = models.CharField(
        max_length=16,
        choices=Outcome.choices,
        default=Outcome.RUNNING,
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"Session ({self.duration_seconds}s · {self.get_outcome_display()})"
