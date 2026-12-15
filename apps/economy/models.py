"""Hybrid Reward Economy models powered by Shadow Points (SP)."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum

from apps.core.models import TimeStampedModel


class RewardWallet(TimeStampedModel):
    """Permanent Vault or Cycle Wallet holding Shadow Points (SP)."""

    class WalletType(models.TextChoices):
        PERMANENT_VAULT = "permanent_vault", "Permanent Vault"
        CYCLE_WALLET = "cycle_wallet", "Cycle Wallet"

    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.CASCADE,
        related_name="reward_wallets",
    )
    wallet_type = models.CharField(max_length=20, choices=WalletType.choices)
    name = models.CharField(max_length=100)
    run = models.ForeignKey(
        "campaigns.Run",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reward_wallets",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["wallet_type", "-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_wallet_type_display()})"

    @property
    def balance(self) -> int:
        total = self.transactions.aggregate(total=Sum("amount"))["total"]
        return int(total or 0)


class RewardItem(TimeStampedModel):
    """Real-life reward purchasable with Shadow Points (SP)."""

    class Tier(models.TextChoices):
        SHORT_TERM = "short_term", "Short-term Reward"
        MID_TERM = "mid_term", "Mid-term Reward"
        LONG_TERM = "long_term", "Long-term Reward"

    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.CASCADE,
        related_name="reward_items",
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    tier = models.CharField(max_length=16, choices=Tier.choices, default=Tier.SHORT_TERM)
    cost_shadow_points = models.PositiveIntegerField()
    target_wallet_type = models.CharField(
        max_length=20,
        choices=RewardWallet.WalletType.choices,
        default=RewardWallet.WalletType.CYCLE_WALLET,
    )
    real_money_rule = models.CharField(
        max_length=180,
        blank=True,
        help_text="Regra opcional de conversão financeira (ex.: 10 SP = R$ 10 na poupança).",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["tier", "cost_shadow_points", "title"]

    def __str__(self) -> str:
        return f"{self.title} ({self.cost_shadow_points} SP)"


class RewardTransaction(models.Model):
    """Append-only immutable ledger for Shadow Points (SP) credits, redemptions, and transfers."""

    class TxType(models.TextChoices):
        QUEST_REWARD = "quest_reward", "Quest Reward"
        MILESTONE_REWARD = "milestone_reward", "Milestone Reward"
        REDEMPTION = "redemption", "Reward Redemption"
        CYCLE_TRANSFER = "cycle_transfer", "Cycle-to-Vault Transfer"

    wallet = models.ForeignKey(
        RewardWallet,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    amount = models.IntegerField(help_text="Positivo para créditos, negativo para resgates/transferências.")
    tx_type = models.CharField(max_length=24, choices=TxType.choices)
    occurrence = models.ForeignKey(
        "quests.QuestOccurrence",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reward_transactions",
    )
    reward_item = models.ForeignKey(
        RewardItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    reason = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        sign = "+" if self.amount >= 0 else ""
        return f"{sign}{self.amount} SP · {self.wallet.name}"

    def clean(self) -> None:
        if self.amount == 0:
            raise ValidationError("RewardTransaction.amount cannot be zero.")

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise PermissionError("RewardTransaction ledger entries are immutable.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("RewardTransaction ledger entries cannot be deleted.")
