from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render

from apps.campaigns.services import RunEngine
from apps.integrations.connectors import HomeAssistantConnector
from apps.integrations.models import IntegrationConnection


@login_required
def hub(request):
    campaign = RunEngine.bootstrap_campaign_for_user(request.user)
    connections = IntegrationConnection.objects.filter(campaign=campaign)
    home_zones = HomeAssistantConnector.build_home_zone_states(campaign)
    return render(
        request,
        "integrations/hub.html",
        {
            "campaign": campaign,
            "connections": connections,
            "home_zones": home_zones,
        },
    )


@login_required
def home_zones_api(request):
    """JSON preview endpoint exposing domestic routine states for Home Assistant sensors/cards."""
    campaign = RunEngine.bootstrap_campaign_for_user(request.user)
    return JsonResponse({"zones": HomeAssistantConnector.build_home_zone_states(campaign)})
