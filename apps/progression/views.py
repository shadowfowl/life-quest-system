from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.campaigns.services import RunEngine
from apps.progression.models import Achievement, Milestone, XPTransaction
from apps.progression.services import ProgressionEngine


@login_required
def overview(request):
    campaign = RunEngine.bootstrap_campaign_for_user(request.user)
    summary = ProgressionEngine.get_summary(campaign)
    xp_ledger = XPTransaction.objects.filter(campaign=campaign).select_related("segment", "skill_node")[:25]
    milestones = Milestone.objects.filter(campaign=campaign).select_related("segment")
    achievements = Achievement.objects.filter(campaign=campaign)
    return render(
        request,
        "progression/overview.html",
        {
            "campaign": campaign,
            "summary": summary,
            "xp_ledger": xp_ledger,
            "milestones": milestones,
            "achievements": achievements,
        },
    )
