"""Economy Engine — Hybrid Shadow Points (SP) economy across Permanent Vault and Cycle Wallet."""

from __future__ import annotations

from dataclasses import dataclass

from django.db import transaction

from apps.economy.models import RewardItem, RewardTransaction, RewardWallet


@dataclass(frozen=True)
class WalletSummary:
    permanent_vault: RewardWallet
    cycle_wallet: RewardWallet
    permanent_vault_balance: int
    cycle_wallet_balance: int
    total_shadow_points: int


class EconomyEngine:
    """Manages Shadow Points (SP) split, redemptions, and explicit end-of-cycle settlements."""

    @staticmethod
    @transaction.atomic
    def ensure_default_wallets(campaign, active_run=None) -> tuple[RewardWallet, RewardWallet]:
        vault, _ = RewardWallet.objects.get_or_create(
            campaign=campaign,
            wallet_type=RewardWallet.WalletType.PERMANENT_VAULT,
            defaults={"name": "Permanent Vault", "is_active": True},
        )
        cycle_wallet = (
            RewardWallet.objects.filter(
                campaign=campaign,
                wallet_type=RewardWallet.WalletType.CYCLE_WALLET,
                is_active=True,
            )
            .order_by("-created_at")
            .first()
        )
        if cycle_wallet is None:
            cycle_wallet = RewardWallet.objects.create(
                campaign=campaign,
                wallet_type=RewardWallet.WalletType.CYCLE_WALLET,
                name="Cycle Wallet",
                run=active_run,
                is_active=True,
            )
        return vault, cycle_wallet

    @staticmethod
    @transaction.atomic
    def award_shadow_points(
        *,
        campaign,
        total_amount: int,
        reason: str,
        vault_split_pct: int = 60,
        occurrence=None,
        active_run=None,
        tx_type: str = RewardTransaction.TxType.QUEST_REWARD,
    ) -> list[RewardTransaction]:
        if total_amount <= 0:
            raise ValueError("Shadow Points award must be strictly positive.")
        if not 0 <= vault_split_pct <= 100:
            raise ValueError("vault_split_pct must be between 0 and 100.")

        vault, cycle_wallet = EconomyEngine.ensure_default_wallets(campaign, active_run=active_run)
        vault_amount = round(total_amount * (vault_split_pct / 100))
        cycle_amount = total_amount - vault_amount

        created: list[RewardTransaction] = []
        if vault_amount > 0:
            created.append(
                RewardTransaction.objects.create(
                    wallet=vault,
                    amount=vault_amount,
                    tx_type=tx_type,
                    occurrence=occurrence,
                    reason=f"{reason} (Vault {vault_split_pct}%)",
                )
            )
        if cycle_amount > 0:
            created.append(
                RewardTransaction.objects.create(
                    wallet=cycle_wallet,
                    amount=cycle_amount,
                    tx_type=tx_type,
                    occurrence=occurrence,
                    reason=f"{reason} (Cycle {100 - vault_split_pct}%)",
                )
            )
        return created

    @staticmethod
    @transaction.atomic
    def redeem_reward(*, wallet: RewardWallet, reward_item: RewardItem) -> RewardTransaction:
        if wallet.balance < reward_item.cost_shadow_points:
            raise ValueError(
                f"Saldo insuficiente em {wallet.name}: {wallet.balance} SP disponíveis, "
                f"{reward_item.cost_shadow_points} SP necessários."
            )
        return RewardTransaction.objects.create(
            wallet=wallet,
            amount=-int(reward_item.cost_shadow_points),
            tx_type=RewardTransaction.TxType.REDEMPTION,
            reward_item=reward_item,
            reason=f"Resgate: {reward_item.title}",
        )

    @staticmethod
    @transaction.atomic
    def transfer_cycle_to_vault(
        *,
        cycle_wallet: RewardWallet,
        vault_wallet: RewardWallet,
        amount: int | None = None,
    ) -> tuple[RewardTransaction, RewardTransaction]:
        available = cycle_wallet.balance
        transfer_amount = available if amount is None else amount
        if transfer_amount <= 0 or transfer_amount > available:
            raise ValueError("Valor inválido para transferência de Cycle Wallet para Permanent Vault.")

        debit = RewardTransaction.objects.create(
            wallet=cycle_wallet,
            amount=-transfer_amount,
            tx_type=RewardTransaction.TxType.CYCLE_TRANSFER,
            reason=f"Transferência de encerramento de ciclo para {vault_wallet.name}",
        )
        credit = RewardTransaction.objects.create(
            wallet=vault_wallet,
            amount=transfer_amount,
            tx_type=RewardTransaction.TxType.CYCLE_TRANSFER,
            reason=f"Recebido de {cycle_wallet.name} no encerramento de ciclo",
        )
        return debit, credit

    @staticmethod
    def get_summary(campaign) -> WalletSummary:
        vault, cycle_wallet = EconomyEngine.ensure_default_wallets(campaign)
        vault_bal = vault.balance
        cycle_bal = cycle_wallet.balance
        return WalletSummary(
            permanent_vault=vault,
            cycle_wallet=cycle_wallet,
            permanent_vault_balance=vault_bal,
            cycle_wallet_balance=cycle_bal,
            total_shadow_points=vault_bal + cycle_bal,
        )
