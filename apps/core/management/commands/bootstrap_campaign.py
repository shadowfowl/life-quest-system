"""Management command to bootstrap a user's default LIFE QUEST campaign, trees, and wallets."""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.campaigns.services import RunEngine


class Command(BaseCommand):
    help = "Inicializa a campanha padrão, 6 árvores de vida, carteiras de Shadow Points e runs iniciais."

    def add_arguments(self, parser):
        parser.add_argument("username", type=str, help="Username do usuário Django.")
        parser.add_argument(
            "--campaign-name",
            type=str,
            default="Minha Campanha",
            help="Nome da campanha inicial.",
        )

    def handle(self, *args, **options):
        User = get_user_model()
        username = options["username"]
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist as exc:
            raise CommandError(f"Usuário '{username}' não encontrado.") from exc

        campaign = RunEngine.bootstrap_campaign_for_user(user, campaign_name=options["campaign_name"])
        self.stdout.write(
            self.style.SUCCESS(
                f"Campanha '{campaign.name}' inicializada para '{username}' "
                f"com {campaign.life_segments.count()} segmentos e {campaign.reward_wallets.count()} carteiras."
            )
        )
