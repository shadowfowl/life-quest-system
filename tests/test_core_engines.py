"""Comprehensive verification tests for LIFE QUEST Phase 2 Core Architecture."""

from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.campaigns.models import MigrationRecord, Run
from apps.campaigns.services import RunEngine
from apps.economy.models import RewardItem, RewardTransaction
from apps.economy.services import EconomyEngine
from apps.integrations.connectors import HomeAssistantConnector
from apps.progression.models import Milestone, SkillNode, XPTransaction
from apps.progression.services import ProgressionEngine
from apps.quests.models import ExecutionSession, Quest, QuestOccurrence, QuestStep
from apps.quests.services import QuestExecutionEngine

User = get_user_model()


@pytest.fixture
def player(db):
    return User.objects.create_user(username="hero", password="strong-password-123")


@pytest.fixture
def campaign(player):
    return RunEngine.bootstrap_campaign_for_user(player, campaign_name="Vida 2026")


def test_bootstrap_creates_segments_wallets_and_runs(campaign):
    assert campaign.life_segments.count() == 6
    assert campaign.reward_wallets.count() == 2
    assert campaign.runs.filter(run_type=Run.RunType.DAILY).exists()
    assert campaign.runs.filter(run_type=Run.RunType.WEEKLY).exists()


def test_xp_ledger_is_immutable_and_enforces_no_xp_loss(campaign):
    personal = campaign.life_segments.get(slug="personal")
    tree = personal.skill_trees.first()
    node = SkillNode.objects.create(tree=tree, name="Rotina Matinal", xp_per_level=50)

    tx = ProgressionEngine.award_xp(
        campaign=campaign,
        amount=65,
        reason="Primeira missão concluída",
        skill_node=node,
    )
    node.refresh_from_db()
    assert node.total_xp == 65
    assert node.level == 2

    # Mutating or deleting XP ledger entries must be blocked
    tx.amount = 10
    with pytest.raises(PermissionError):
        tx.save()
    with pytest.raises(PermissionError):
        tx.delete()

    # Non-positive XP is rejected
    with pytest.raises(ValueError):
        ProgressionEngine.award_xp(campaign=campaign, amount=0, reason="Zero XP")
    with pytest.raises(ValidationError):
        XPTransaction.objects.create(campaign=campaign, amount=0, reason="Direct zero")


def test_recovery_xp_and_milestone_unlock(campaign):
    personal = campaign.life_segments.get(slug="personal")
    quest = Quest.objects.create(campaign=campaign, segment=personal, title="Retomar leitura")
    occ = QuestOccurrence.objects.create(quest=quest)

    ProgressionEngine.award_recovery_xp(campaign=campaign, occurrence=occ, bonus_xp=20)
    assert campaign.achievements.filter(code="comeback").exists()

    milestone = Milestone.objects.create(
        campaign=campaign,
        segment=personal,
        title="Primeira Semana Consistente",
        xp_reward=150,
        shadow_points_reward=40,
    )
    ProgressionEngine.complete_milestone(milestone)
    summary = ProgressionEngine.get_summary(campaign)
    wallets = EconomyEngine.get_summary(campaign)

    assert summary.total_xp == 170
    assert wallets.permanent_vault_balance == 40
    assert wallets.cycle_wallet_balance == 0


def test_shadow_points_split_redemption_and_cycle_transfer(campaign):
    EconomyEngine.award_shadow_points(
        campaign=campaign,
        total_amount=50,
        reason="Missão semanal",
        vault_split_pct=60,
    )
    summary = EconomyEngine.get_summary(campaign)
    assert summary.permanent_vault_balance == 30
    assert summary.cycle_wallet_balance == 20
    assert summary.total_shadow_points == 50

    coffee = RewardItem.objects.create(
        campaign=campaign,
        title="Café especial",
        cost_shadow_points=15,
    )
    redemption = EconomyEngine.redeem_reward(wallet=summary.cycle_wallet, reward_item=coffee)
    assert redemption.amount == -15
    assert EconomyEngine.get_summary(campaign).cycle_wallet_balance == 5

    # Insufficient balance raises ValueError
    with pytest.raises(ValueError):
        EconomyEngine.redeem_reward(wallet=summary.cycle_wallet, reward_item=coffee)

    # Explicit transfer of remaining cycle SP to Permanent Vault
    EconomyEngine.transfer_cycle_to_vault(
        cycle_wallet=summary.cycle_wallet,
        vault_wallet=summary.permanent_vault,
    )
    final_summary = EconomyEngine.get_summary(campaign)
    assert final_summary.cycle_wallet_balance == 0
    assert final_summary.permanent_vault_balance == 35

    # RewardTransaction is also immutable
    with pytest.raises(PermissionError):
        redemption.delete()


def test_quest_execution_steps_timer_and_idempotency(campaign):
    daily = campaign.runs.filter(run_type=Run.RunType.DAILY).first()
    quest = Quest.objects.create(
        campaign=campaign,
        title="Estudar Django",
        xp_reward=30,
        xp_award_mode=Quest.XPAwardMode.PER_STEP,
        shadow_points_reward=20,
        vault_split_pct=50,
    )
    occ = QuestOccurrence.objects.create(quest=quest, run=daily)
    step1 = QuestStep.objects.create(occurrence=occ, title="Ler docs", order=1, xp_reward=10)
    step2 = QuestStep.objects.create(occurrence=occ, title="Criar testes", order=2, xp_reward=20)

    session = QuestExecutionEngine.start_session(occurrence=occ, step=step1)
    QuestExecutionEngine.stop_session(session=session, outcome=ExecutionSession.Outcome.PARTIAL, duration_seconds=600)
    occ.refresh_from_db()
    assert occ.actual_seconds == 600
    assert occ.actual_minutes == 10

    QuestExecutionEngine.complete_step(step1)
    assert ProgressionEngine.get_summary(campaign).total_xp == 10

    QuestExecutionEngine.complete_occurrence(occ)
    QuestExecutionEngine.complete_occurrence(occ)  # Idempotent call must not double-award

    assert ProgressionEngine.get_summary(campaign).total_xp == 30
    wallets = EconomyEngine.get_summary(campaign)
    assert wallets.permanent_vault_balance == 10
    assert wallets.cycle_wallet_balance == 10


def test_run_extraction_migration_stagnation_and_obsidian_export(campaign, tmp_path, settings):
    settings.OBSIDIAN_EXPORT_DIR = tmp_path
    daily = campaign.runs.filter(run_type=Run.RunType.DAILY).first()
    next_daily = Run.objects.create(
        campaign=campaign,
        run_type=Run.RunType.DAILY,
        status=Run.Status.PREPARATION,
        title="Next Daily",
    )
    quest = Quest.objects.create(campaign=campaign, title="Organizar cabos")
    occ = QuestOccurrence.objects.create(quest=quest, run=daily, carry_forward_count=2)

    review = RunEngine.extract_and_close_run(
        run=daily,
        migrations={occ.id: MigrationRecord.Destination.CARRY_FORWARD},
        summary="Bom dia produtivo",
        next_run=next_daily,
        export_markdown=True,
    )

    carried = next_daily.occurrences.get(quest=quest)
    assert carried.carry_forward_count == 3
    assert carried.needs_stagnation_review is True
    assert review.exported_markdown_path != ""
    assert (tmp_path / f"run-review-daily-{daily.start_date.isoformat()}-{daily.id}.md").exists()


def test_home_assistant_zone_states_and_views(client, player, campaign):
    personal = campaign.life_segments.get(slug="personal")
    quest = Quest.objects.create(
        campaign=campaign,
        segment=personal,
        title="Limpar a sala",
        quest_type=Quest.QuestType.ROUTINE,
        recurrence_window_days=7,
        home_zone="sala",
    )
    zones_before = HomeAssistantConnector.build_home_zone_states(campaign)
    assert len(zones_before) == 1
    assert zones_before[0]["state"] == "overdue"
    assert zones_before[0]["is_clean"] is False

    occ = QuestOccurrence.objects.create(quest=quest)
    QuestExecutionEngine.complete_occurrence(occ)

    zones_after = HomeAssistantConnector.build_home_zone_states(campaign)
    assert zones_after[0]["state"] == "clean"
    assert zones_after[0]["is_clean"] is True

    # Healthcheck works anonymously
    resp = client.get(reverse("core:health"))
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    # Authenticated pages render cleanly + HTMX feature flag toggle works
    client.force_login(player)
    for url_name in [
        "core:dashboard",
        "campaigns:overview",
        "progression:overview",
        "economy:overview",
        "integrations:hub",
    ]:
        page = client.get(reverse(url_name))
        assert page.status_code == 200

    zones_resp = client.get(reverse("integrations:home_zones_api"))
    assert zones_resp.status_code == 200
    assert zones_resp.json()["zones"][0]["entity_id"] == "sensor.lifequest_sala"

    toggle_resp = client.post(
        reverse("core:toggle_feature", kwargs={"flag_name": "pressure_engine"}),
        HTTP_HX_REQUEST="true",
    )
    assert toggle_resp.status_code == 200
    player.player_profile.refresh_from_db()
    assert player.player_profile.is_feature_enabled("pressure_engine") is True
