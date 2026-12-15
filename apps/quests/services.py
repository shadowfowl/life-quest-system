"""Quest Execution Engine — Step completion, Quest Timer sessions, and idempotent reward payouts."""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.economy.services import EconomyEngine
from apps.progression.models import XPTransaction
from apps.progression.services import ProgressionEngine
from apps.quests.models import ExecutionSession, Quest, QuestOccurrence, QuestStep


class QuestExecutionEngine:
    """Orchestrates real execution sessions, step progress, and atomic XP / Shadow Points rewards."""

    @staticmethod
    @transaction.atomic
    def start_session(*, occurrence: QuestOccurrence, step: QuestStep | None = None) -> ExecutionSession:
        now = timezone.now()
        if occurrence.started_at is None:
            occurrence.started_at = now
        occurrence.status = QuestOccurrence.Status.IN_PROGRESS
        occurrence.save(update_fields=["started_at", "status", "updated_at"])

        return ExecutionSession.objects.create(
            occurrence=occurrence,
            step=step,
            started_at=now,
            outcome=ExecutionSession.Outcome.RUNNING,
        )

    @staticmethod
    @transaction.atomic
    def stop_session(
        *,
        session: ExecutionSession,
        outcome: str = ExecutionSession.Outcome.PARTIAL,
        duration_seconds: int | None = None,
        notes: str = "",
    ) -> ExecutionSession:
        now = timezone.now()
        elapsed = (
            duration_seconds
            if duration_seconds is not None
            else max(int((now - session.started_at).total_seconds()), 1)
        )
        session.ended_at = now
        session.duration_seconds = elapsed
        session.outcome = outcome
        if notes:
            session.notes = notes
        session.save(update_fields=["ended_at", "duration_seconds", "outcome", "notes", "updated_at"])

        occurrence = session.occurrence
        occurrence.actual_seconds += elapsed
        if outcome in {ExecutionSession.Outcome.PARTIAL, ExecutionSession.Outcome.INTERRUPTED}:
            occurrence.status = QuestOccurrence.Status.PAUSED
        occurrence.save(update_fields=["actual_seconds", "status", "updated_at"])
        return session

    @staticmethod
    @transaction.atomic
    def complete_step(step: QuestStep) -> QuestStep:
        if step.is_completed:
            return step

        step.is_completed = True
        step.completed_at = timezone.now()
        step.save(update_fields=["is_completed", "completed_at", "updated_at"])

        occurrence = step.occurrence
        quest = occurrence.quest
        if quest.xp_award_mode == Quest.XPAwardMode.PER_STEP and not step.xp_awarded and step.xp_reward > 0:
            ProgressionEngine.award_xp(
                campaign=quest.campaign,
                amount=step.xp_reward,
                reason=f"Etapa concluída: {step.title} ({quest.title})",
                source_type=XPTransaction.SourceType.STEP_EXECUTION,
                segment=quest.segment,
                skill_node=quest.skill_node,
                occurrence=occurrence,
            )
            step.xp_awarded = True
            step.save(update_fields=["xp_awarded", "updated_at"])

        return step

    @staticmethod
    @transaction.atomic
    def complete_occurrence(occurrence: QuestOccurrence) -> QuestOccurrence:
        if occurrence.status == QuestOccurrence.Status.COMPLETED and occurrence.xp_awarded:
            return occurrence

        quest = occurrence.quest
        now = timezone.now()
        occurrence.status = QuestOccurrence.Status.COMPLETED
        occurrence.completed_at = occurrence.completed_at or now
        occurrence.save(update_fields=["status", "completed_at", "updated_at"])

        if not occurrence.xp_awarded and quest.xp_reward > 0:
            source = (
                XPTransaction.SourceType.PROJECT_COMPLETION
                if quest.quest_type == Quest.QuestType.BOSS
                else XPTransaction.SourceType.EXECUTION
            )
            if quest.xp_award_mode == Quest.XPAwardMode.ON_COMPLETE:
                ProgressionEngine.award_xp(
                    campaign=quest.campaign,
                    amount=quest.xp_reward,
                    reason=f"Quest concluída: {quest.title}",
                    source_type=source,
                    segment=quest.segment,
                    skill_node=quest.skill_node,
                    occurrence=occurrence,
                )
            else:
                remaining_steps = occurrence.steps.filter(xp_awarded=False)
                for step in remaining_steps:
                    QuestExecutionEngine.complete_step(step)
            occurrence.xp_awarded = True

        if not occurrence.shadow_points_awarded and quest.shadow_points_reward > 0:
            EconomyEngine.award_shadow_points(
                campaign=quest.campaign,
                total_amount=quest.shadow_points_reward,
                reason=f"Quest concluída: {quest.title}",
                vault_split_pct=quest.vault_split_pct,
                occurrence=occurrence,
                active_run=occurrence.run,
            )
            occurrence.shadow_points_awarded = True

        occurrence.save(update_fields=["xp_awarded", "shadow_points_awarded", "updated_at"])
        return occurrence
