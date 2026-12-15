from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.campaigns.services import RunEngine
from apps.economy.models import RewardItem, RewardTransaction
from apps.economy.services import EconomyEngine


@login_required
def overview(request):
    campaign = RunEngine.bootstrap_campaign_for_user(request.user)
    wallets = EconomyEngine.get_summary(campaign)
    items = RewardItem.objects.filter(campaign=campaign, is_active=True)
    transactions = RewardTransaction.objects.filter(wallet__campaign=campaign).select_related("wallet")[:25]
    return render(
        request,
        "economy/overview.html",
        {
            "campaign": campaign,
            "wallets": wallets,
            "items": items,
            "transactions": transactions,
        },
    )
