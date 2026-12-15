"""Progression Engine — Permanent XP ledger, 6 Life Segments, Skill Nodes, Milestones & Achievements."""

from __future__ import annotations

from dataclasses import dataclass

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.progression.models import (
    Achievement,
    LifeSegment,
    Milestone,
    SkillNode,
    SkillTree,
    XPTransaction,
)

DEFAULT_LIFE_SEGMENTS: list[tuple[str, str, str, list[str]]] = [
    (
        LifeSegment.DefaultSlug.PERSONAL,
        "Personal",
        "Autonomia, organização, casa e autocuidado.",
        ["Organization", "Home Management", "Self-Care"],
    ),
    (
        LifeSegment.DefaultSlug.PROFESSIONAL,
        "Professional",
        "Carreira, competências técnicas e projetos.",
        ["Technical Skills", "Career Development", "Communication"],
    ),
    (
        LifeSegment.DefaultSlug.HOBBY,
        "Hobby",
        "Criatividade, lazer e exploração.",
        ["Creative Projects", "Reading", "Exploration"],
    ),
    (
        LifeSegment.DefaultSlug.RELATIONSHIP,
        "Relationship",
        "Conexões, presença e convivência.",
        ["Family", "Friends", "Social Skills"],
    ),
    (
        LifeSegment.DefaultSlug.MENTAL,
        "Mental",
        "Aprendizado, reflexão e desenvolvimento intelectual.",
        ["Learning", "Critical Thinking", "Reflection"],
    ),
    (
        LifeSegment.DefaultSlug.SPIRITUAL,
        "Spiritual",
        "Propósito, valores e práticas pessoais.",
        ["Purpose", "Values", "Mindfulness"],
    ),
]

XP_PER_CAMPAIGN_LEVEL = 250


@dataclass(frozen=True)
class ProgressionSummary:
    total_xp: int
    level: int
    xp_in_current_level: int
    xp_to_next_level: int
    level_progress_pct: int
    segment_totals: list[dict]


class ProgressionEngine:
    """Core engine managing immutable XP progression and permanent skill evolution."""

    @staticmethod
    @transaction.atomic
    def bootstrap_default_segments(campaign) -> list[LifeSegment]:
        segments: list[LifeSegment] = []
        for order, (slug, name, description, starter_trees) in enumerate(DEFAULT_LIFE_SEGMENTS, start=1):
            segment, _ = LifeSegment.objects.get_or_create(
                campaign=campaign,
                slug=slug,
                defaults={"name": name, "description": description, "order": order},
            )
            for tree_name in starter_trees:
                SkillTree.objects.get_or_create(segment=segment, name=tree_name)
            segments.append(segment)
        return segments

    @staticmethod
    @transaction.atomic
    def award_xp(
        *,
        campaign,
        amount: int,
        reason: str,
        source_type: str = XPTransaction.SourceType.EXECUTION,
        segment: LifeSegment | None = None,
        skill_node: SkillNode | None = None,
        occurrence=None,
    ) -> XPTransaction:
        if amount <= 0:
            raise ValueError("XP award must be strictly positive (Law: No XP Loss).")

        resolved_segment = segment
        if resolved_segment is None and skill_node is not None:
            resolved_segment = skill_node.tree.segment

        tx = XPTransaction.objects.create(
            campaign=campaign,
            segment=resolved_segment,
            skill_node=skill_node,
            occurrence=occurrence,
            amount=amount,
            source_type=source_type,
            reason=reason,
        )

        if skill_node is not None:
            skill_node.total_xp += amount
            skill_node.level = 1 + (skill_node.total_xp // max(skill_node.xp_per_level, 1))
            skill_node.save(update_fields=["total_xp", "level", "updated_at"])

        ProgressionEngine.unlock_achievement(
            campaign=campaign,
            code="first_xp",
            title="First Steps",
            description="Registrou o primeiro ganho de XP na campanha.",
        )
        return tx

    @staticmethod
    @transaction.atomic
    def award_recovery_xp(*, campaign, occurrence, bonus_xp: int = 15) -> XPTransaction:
        tx = ProgressionEngine.award_xp(
            campaign=campaign,
            amount=bonus_xp,
            reason=f"Recovery XP: retomou '{occurrence.quest.title}'",
            source_type=XPTransaction.SourceType.RECOVERY_XP,
            segment=occurrence.quest.segment,
            skill_node=occurrence.quest.skill_node,
            occurrence=occurrence,
        )
        ProgressionEngine.unlock_achievement(
            campaign=campaign,
            code="comeback",
            title="Comeback",
            description="Retomou uma missão após pausa e ganhou Recovery XP.",
        )
        return tx

    @staticmethod
    def unlock_achievement(*, campaign, code: str, title: str, description: str = "") -> tuple[Achievement, bool]:
        return Achievement.objects.get_or_create(
            campaign=campaign,
            code=code,
            defaults={"title": title, "description": description},
        )

    @staticmethod
    @transaction.atomic
    def complete_milestone(milestone: Milestone, active_run=None) -> Milestone:
        if milestone.is_achieved:
            return milestone

        milestone.is_achieved = True
        milestone.achieved_at = timezone.now()
        milestone.save(update_fields=["is_achieved", "achieved_at", "updated_at"])

        if milestone.xp_reward > 0:
            ProgressionEngine.award_xp(
                campaign=milestone.campaign,
                amount=milestone.xp_reward,
                reason=f"Milestone desbloqueado: {milestone.title}",
                source_type=XPTransaction.SourceType.MILESTONE,
                segment=milestone.segment,
            )

        if milestone.shadow_points_reward > 0:
            from apps.economy.models import RewardTransaction
            from apps.economy.services import EconomyEngine

            EconomyEngine.award_shadow_points(
                campaign=milestone.campaign,
                total_amount=milestone.shadow_points_reward,
                reason=f"Milestone: {milestone.title}",
                vault_split_pct=100,
                active_run=active_run,
                tx_type=RewardTransaction.TxType.MILESTONE_REWARD,
            )

        return milestone

    @staticmethod
    def get_summary(campaign) -> ProgressionSummary:
        total_xp = int(
            XPTransaction.objects.filter(campaign=campaign).aggregate(total=Sum("amount"))["total"] or 0
        )
        level = 1 + (total_xp // XP_PER_CAMPAIGN_LEVEL)
        xp_in_level = total_xp % XP_PER_CAMPAIGN_LEVEL
        progress_pct = int((xp_in_level / XP_PER_CAMPAIGN_LEVEL) * 100)

        segment_totals = []
        for segment in campaign.life_segments.all():
            seg_xp = int(
                XPTransaction.objects.filter(campaign=campaign, segment=segment).aggregate(total=Sum("amount"))[
                    "total"
                ]
                or 0
            )
            seg_level = 1 + (seg_xp // 100)
            segment_totals.append(
                {
                    "segment": segment,
                    "xp": seg_xp,
                    "level": seg_level,
                    "progress_pct": seg_xp % 100,
                }
            )

        return ProgressionSummary(
            total_xp=total_xp,
            level=level,
            xp_in_current_level=xp_in_level,
            xp_to_next_level=XP_PER_CAMPAIGN_LEVEL - xp_in_level,
            level_progress_pct=progress_pct,
            segment_totals=segment_totals,
        )
