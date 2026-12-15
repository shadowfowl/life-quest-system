"""Hexagonal modular connector contracts for Nextcloud Calendar, Home Assistant, and Obsidian."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from apps.integrations.models import IntegrationConnection
from apps.quests.models import Quest, QuestOccurrence


class BaseConnector(ABC):
    provider_code: str

    def __init__(self, connection: IntegrationConnection):
        self.connection = connection

    @abstractmethod
    def healthcheck(self) -> dict:
        """Returns connector readiness status without leaking secrets."""


class NextcloudCalDAVConnector(BaseConnector):
    """Phase 5 adapter contract: imports Nextcloud CalDAV events into Time Worker blocks."""

    provider_code = IntegrationConnection.Provider.NEXTCLOUD_CALDAV

    def healthcheck(self) -> dict:
        caldav_url = self.connection.config.get("caldav_url", "")
        return {
            "provider": self.provider_code,
            "configured": bool(caldav_url),
            "status": "ready_for_phase_5_sync" if caldav_url else "not_configured",
        }


class HomeAssistantConnector(BaseConnector):
    """Phase 6 adapter contract: publishes room cleanliness / domestic routine states to Home Assistant."""

    provider_code = IntegrationConnection.Provider.HOME_ASSISTANT

    def healthcheck(self) -> dict:
        ha_url = self.connection.config.get("home_assistant_url", "")
        return {
            "provider": self.provider_code,
            "configured": bool(ha_url),
            "status": "ready_for_phase_6_sync" if ha_url else "not_configured",
        }

    @staticmethod
    def build_home_zone_states(campaign) -> list[dict]:
        """Builds clean JSON state payload for Home Assistant cards (e.g., sala_limpa, quarto_limpo)."""
        now = timezone.now()
        zones: list[dict] = []
        quests = Quest.objects.filter(
            campaign=campaign,
            is_active=True,
            archived=False,
        ).exclude(home_zone="")

        for quest in quests:
            last_done = (
                QuestOccurrence.objects.filter(
                    quest=quest,
                    status=QuestOccurrence.Status.COMPLETED,
                )
                .order_by("-completed_at")
                .first()
            )
            window_days = quest.recurrence_window_days or 7
            if last_done is None or last_done.completed_at is None:
                state = "overdue"
                days_since = None
            else:
                elapsed = now - last_done.completed_at
                days_since = round(elapsed.total_seconds() / 86400, 1)
                if elapsed <= timedelta(days=window_days * 0.7):
                    state = "clean"
                elif elapsed <= timedelta(days=window_days):
                    state = "due_soon"
                else:
                    state = "overdue"

            zones.append(
                {
                    "entity_id": f"sensor.lifequest_{quest.home_zone}",
                    "home_zone": quest.home_zone,
                    "quest_title": quest.title,
                    "state": state,
                    "is_clean": state == "clean",
                    "days_since_last_completed": days_since,
                    "last_completed_at": (
                        last_done.completed_at.isoformat() if last_done and last_done.completed_at else None
                    ),
                    "recurrence_window_days": window_days,
                }
            )
        return zones


class ObsidianMarkdownConnector(BaseConnector):
    """Exports Run Reviews and campaign snapshots as Obsidian-ready Markdown with YAML frontmatter."""

    provider_code = IntegrationConnection.Provider.OBSIDIAN_MARKDOWN

    def healthcheck(self) -> dict:
        export_dir = Path(self.connection.config.get("export_dir") or settings.OBSIDIAN_EXPORT_DIR)
        return {
            "provider": self.provider_code,
            "configured": True,
            "export_dir": str(export_dir),
            "exists": export_dir.exists(),
        }

    @staticmethod
    def export_run_review(review, export_dir: Path | None = None) -> Path:
        target_dir = Path(export_dir or settings.OBSIDIAN_EXPORT_DIR)
        target_dir.mkdir(parents=True, exist_ok=True)
        run = review.run
        filename = f"run-review-{run.run_type}-{run.start_date.isoformat()}-{run.id}.md"
        file_path = target_dir / filename
        content = (
            "---\n"
            f"title: \"Run Review — {run.title or run.get_run_type_display()}\"\n"
            f"run_type: {run.run_type}\n"
            f"start_date: {run.start_date.isoformat()}\n"
            f"end_date: {run.end_date.isoformat()}\n"
            f"xp_earned: {review.xp_earned}\n"
            f"shadow_points_earned: {review.shadow_points_earned}\n"
            "tags:\n"
            "  - lifequest\n"
            "  - run-review\n"
            "---\n\n"
            f"# Run Review — {run.title or run.get_run_type_display()}\n\n"
            f"- **Quests concluídas:** {review.completed_count}\n"
            f"- **Quests migradas:** {review.migrated_count}\n"
            f"- **XP ganho:** +{review.xp_earned} XP\n"
            f"- **Shadow Points ganhos:** +{review.shadow_points_earned} SP\n\n"
            "## Resumo\n"
            f"{review.summary or '_Sem resumo registrado._'}\n\n"
            "## Conquistas / Vitórias\n"
            f"{review.wins or '_Sem notas registradas._'}\n\n"
            "## Aprendizados\n"
            f"{review.lessons_learned or '_Sem aprendizados registrados._'}\n"
        )
        file_path.write_text(content, encoding="utf-8")
        return file_path
