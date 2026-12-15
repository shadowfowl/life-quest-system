"""Run Engine & Migration Engine — Bootstrap campaigns, run lifecycles, and Quest Migration."""

from __future__ import annotations

from datetime import timedelta

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.campaigns.models import Campaign, MigrationRecord, Run, RunReview
from apps.core.models import PlayerProfile
from apps.economy.models import RewardTransaction
from apps.economy.services import EconomyEngine
from apps.progression.models import XPTransaction
from apps.progression.services import ProgressionEngine
from apps.quests.models import QuestOccurrence


class RunEngine:
    """Manages Campaign bootstrap and Run lifecycle transitions."""

    @staticmethod
    @transaction.atomic
    def bootstrap_campaign_for_user(user, campaign_name: str = "Minha Campanha") -> Campaign:
        PlayerProfile.objects.get_or_create(
            user=user,
            defaults={"display_name": user.get_full_name() or user.get_username()},
        )
        campaign = Campaign.objects.filter(owner=user, is_active=True).first()
        if campaign is None:
            campaign = Campaign.objects.create(owner=user, name=campaign_name, is_active=True)

        ProgressionEngine.bootstrap_default_segments(campaign)

        today = timezone.localdate()
        weekly_run = Run.objects.filter(
            campaign=campaign,
            run_type=Run.RunType.WEEKLY,
            status__in=[Run.Status.PREPARATION, Run.Status.ACTIVE],
        ).first()
        if weekly_run is None:
            weekly_run = Run.objects.create(
                campaign=campaign,
                run_type=Run.RunType.WEEKLY,
                status=Run.Status.ACTIVE,
                title=f"Expedição Semanal ({today.isoformat()})",
                start_date=today,
                end_date=today + timedelta(days=6),
            )

        daily_run = Run.objects.filter(
            campaign=campaign,
            run_type=Run.RunType.DAILY,
            status__in=[Run.Status.PREPARATION, Run.Status.ACTIVE],
        ).first()
        if daily_run is None:
            daily_run = Run.objects.create(
                campaign=campaign,
                parent_run=weekly_run,
                run_type=Run.RunType.DAILY,
                status=Run.Status.ACTIVE,
                title=f"Daily Run ({today.isoformat()})",
                start_date=today,
                end_date=today,
            )

        EconomyEngine.ensure_default_wallets(campaign, active_run=weekly_run)
        return campaign

    @staticmethod
    @transaction.atomic
    def extract_and_close_run(
        *,
        run: Run,
        migrations: dict[int, str] | None = None,
        summary: str = "",
        wins: str = "",
        lessons_learned: str = "",
        next_run: Run | None = None,
        award_reflection_xp: bool = True,
        export_markdown: bool = False,
    ) -> RunReview:
        """Closes a Run, records Extraction & Review, and applies Quest Migration rules."""
        migrations = migrations or {}
        occurrences = list(run.occurrences.select_related("quest"))
        completed_occurrences = [o for o in occurrences if o.status == QuestOccurrence.Status.COMPLETED]
        incomplete_occurrences = [
            o
            for o in occurrences
            if o.status
            not in {
                QuestOccurrence.Status.COMPLETED,
                QuestOccurrence.Status.CANCELLED,
                QuestOccurrence.Status.SKIPPED,
            }
        ]

        occurrence_ids = [o.id for o in occurrences]
        xp_earned = int(
            XPTransaction.objects.filter(occurrence_id__in=occurrence_ids).aggregate(total=Sum("amount"))[
                "total"
            ]
            or 0
        )
        sp_earned = int(
            RewardTransaction.objects.filter(
                occurrence_id__in=occurrence_ids,
                amount__gt=0,
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        run.status = Run.Status.COMPLETED
        run.closed_at = timezone.now()
        run.save(update_fields=["status", "closed_at", "updated_at"])

        review = RunReview.objects.create(
            run=run,
            summary=summary,
            wins=wins,
            lessons_learned=lessons_learned,
            completed_count=len(completed_occurrences),
            migrated_count=len(incomplete_occurrences),
            xp_earned=xp_earned,
            shadow_points_earned=sp_earned,
        )

        for occ in incomplete_occurrences:
            dest = migrations.get(occ.id, MigrationRecord.Destination.BACKLOG)
            MigrationEngine.apply_migration(review=review, occurrence=occ, destination=dest, next_run=next_run)

        if award_reflection_xp:
            ProgressionEngine.award_xp(
                campaign=run.campaign,
                amount=10,
                reason=f"Extraction & Review concluído: {run.title or run.get_run_type_display()}",
                source_type=XPTransaction.SourceType.REFLECTION,
            )

        if export_markdown:
            from apps.integrations.connectors import ObsidianMarkdownConnector

            exported_path = ObsidianMarkdownConnector.export_run_review(review)
            review.exported_markdown_path = str(exported_path)
            review.save(update_fields=["exported_markdown_path", "updated_at"])

        return review


class MigrationEngine:
    """Applies IDEA 0.1 Quest Migration destinations without duplicating Quest identities."""

    @staticmethod
    @transaction.atomic
    def apply_migration(
        *,
        review: RunReview,
        occurrence: QuestOccurrence,
        destination: str,
        next_run: Run | None = None,
        note: str = "",
    ) -> MigrationRecord:
        next_carry_count = occurrence.carry_forward_count
        if destination == MigrationRecord.Destination.CARRY_FORWARD:
            next_carry_count += 1
            occurrence.status = QuestOccurrence.Status.CARRIED_FORWARD
            occurrence.save(update_fields=["status", "updated_at"])
            if next_run is not None:
                QuestOccurrence.objects.create(
                    quest=occurrence.quest,
                    run=next_run,
                    status=QuestOccurrence.Status.PLANNED,
                    due_at=occurrence.due_at,
                    carry_forward_count=next_carry_count,
                )
        elif destination == MigrationRecord.Destination.CANCELLED:
            occurrence.status = QuestOccurrence.Status.CANCELLED
            occurrence.save(update_fields=["status", "updated_at"])
        else:
            # Backlog, Someday, or Reassess detach the occurrence from active execution
            occurrence.status = QuestOccurrence.Status.PAUSED
            occurrence.save(update_fields=["status", "updated_at"])

        return MigrationRecord.objects.create(
            review=review,
            occurrence=occurrence,
            destination=destination,
            carry_count_at_migration=next_carry_count,
            note=note,
        )
