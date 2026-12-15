from django.contrib import admin

from apps.economy.models import RewardItem, RewardTransaction, RewardWallet


@admin.register(RewardWallet)
class RewardWalletAdmin(admin.ModelAdmin):
    list_display = ("name", "wallet_type", "campaign", "balance", "is_active")
    list_filter = ("wallet_type", "is_active")


@admin.register(RewardItem)
class RewardItemAdmin(admin.ModelAdmin):
    list_display = ("title", "tier", "cost_shadow_points", "target_wallet_type", "is_active")
    list_filter = ("tier", "target_wallet_type", "is_active")


@admin.register(RewardTransaction)
class RewardTransactionAdmin(admin.ModelAdmin):
    list_display = ("wallet", "amount", "tx_type", "reason", "created_at")
    list_filter = ("tx_type", "wallet__wallet_type")
    readonly_fields = ("wallet", "amount", "tx_type", "occurrence", "reward_item", "reason", "created_at")

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
