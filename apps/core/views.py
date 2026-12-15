"""Core views: healthcheck, auth, initial Control Panel Dashboard, and HTMX feature toggles."""

from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.campaigns.models import Run
from apps.campaigns.services import RunEngine
from apps.core.models import PlayerProfile
from apps.economy.services import EconomyEngine
from apps.progression.models import XPTransaction
from apps.progression.services import ProgressionEngine
from apps.quests.models import QuestOccurrence


def healthcheck(request):
    """Lightweight container health endpoint verifying DB connectivity."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok", "service": "lifequest"})


@login_required
def dashboard(request):
    """Initial Control Panel Dashboard uniting Campaign, Active Runs, XP, and Shadow Points."""
    campaign = RunEngine.bootstrap_campaign_for_user(request.user)
    progression = ProgressionEngine.get_summary(campaign)
    wallets = EconomyEngine.get_summary(campaign)
    active_daily = (
        Run.objects.filter(
            campaign=campaign,
            run_type=Run.RunType.DAILY,
            status__in=[Run.Status.PREPARATION, Run.Status.ACTIVE],
        )
        .order_by("-start_date")
        .first()
    )
    active_weekly = (
        Run.objects.filter(
            campaign=campaign,
            run_type=Run.RunType.WEEKLY,
            status__in=[Run.Status.PREPARATION, Run.Status.ACTIVE],
        )
        .order_by("-start_date")
        .first()
    )
    daily_occurrences = (
        QuestOccurrence.objects.filter(run=active_daily).select_related("quest", "quest__segment")
        if active_daily
        else []
    )
    recent_xp = XPTransaction.objects.filter(campaign=campaign).select_related("segment")[:6]

    context = {
        "campaign": campaign,
        "progression": progression,
        "wallets": wallets,
        "active_daily": active_daily,
        "active_weekly": active_weekly,
        "daily_occurrences": daily_occurrences,
        "recent_xp": recent_xp,
        "feature_flags": request.user.player_profile.get_effective_features(),
    }
    return render(request, "core/dashboard.html", context)


@login_required
@require_POST
def toggle_feature_flag(request, flag_name: str):
    """HTMX endpoint to enable/disable modular features per user without redeployment."""
    profile, _ = PlayerProfile.objects.get_or_create(user=request.user)
    effective = profile.get_effective_features()
    if flag_name in effective:
        flags = dict(profile.feature_flags or {})
        flags[flag_name] = not effective[flag_name]
        profile.feature_flags = flags
        profile.save(update_fields=["feature_flags", "updated_at"])

    if request.htmx:
        return render(
            request,
            "core/partials/feature_flags.html",
            {"feature_flags": profile.get_effective_features()},
        )
    return redirect("core:dashboard")
