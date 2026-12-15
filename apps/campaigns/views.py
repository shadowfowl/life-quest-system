from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.campaigns.models import Run, Season
from apps.campaigns.services import RunEngine


@login_required
def overview(request):
    campaign = RunEngine.bootstrap_campaign_for_user(request.user)
    runs = Run.objects.filter(campaign=campaign).select_related("parent_run", "season")[:20]
    seasons = Season.objects.filter(campaign=campaign)
    return render(
        request,
        "campaigns/overview.html",
        {"campaign": campaign, "runs": runs, "seasons": seasons},
    )
