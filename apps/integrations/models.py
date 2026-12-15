"""Modular integration connection and idempotent external event models."""

from __future__ import annotations

from django.db import models

from apps.core.models import TimeStampedModel


class IntegrationConnection(TimeStampedModel):
    """Configured external tool connector (Nextcloud CalDAV, Home Assistant, Obsidian/Markdown)."""

    class Provider(models.TextChoices):
        NEXTCLOUD_CALDAV = "nextcloud_caldav", "Nextcloud Calendar (CalDAV)"
        HOME_ASSISTANT = "home_assistant", "Home Assistant"
        OBSIDIAN_MARKDOWN = "obsidian_markdown", "Obsidian / Markdown Vault"

    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.CASCADE,
        related_name="integrations",
    )
    provider = models.CharField(max_length=32, choices=Provider.choices)
    name = models.CharField(max_length=120)
    is_enabled = models.BooleanField(default=False)
    config = models.JSONField(
        default=dict,
        blank=True,
        help_text="Configurações não-secretas (URL base, calendário alvo, pasta de exportação).",
    )
    last_synced_at = models.DateTimeField(null=True, blank=True)
    last_status = models.CharField(max_length=60, default="not_configured")

    class Meta:
        unique_together = ("campaign", "provider", "name")
        ordering = ["provider", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_provider_display()})"


class ExternalEvent(TimeStampedModel):
    """Idempotent inbox for inbound signals from external connectors."""

    connection = models.ForeignKey(
        IntegrationConnection,
        on_delete=models.CASCADE,
        related_name="events",
    )
    external_id = models.CharField(max_length=180)
    event_type = models.CharField(max_length=80)
    payload = models.JSONField(default=dict, blank=True)
    processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("connection", "external_id")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.connection.provider}:{self.event_type} ({self.external_id})"
