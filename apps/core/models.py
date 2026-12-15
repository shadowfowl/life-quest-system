"""Core models: timestamped base and modular player profile with feature flags."""

from __future__ import annotations

from datetime import time

from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class PlayerProfile(TimeStampedModel):
    """Per-user preferences, quiet hours, and modular feature toggles."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="player_profile",
    )
    display_name = models.CharField(max_length=120, blank=True)
    daily_time_block_minutes = models.PositiveSmallIntegerField(default=30)
    contingency_reserve_pct = models.PositiveSmallIntegerField(default=20)
    quiet_hours_start = models.TimeField(default=time(22, 0))
    quiet_hours_end = models.TimeField(default=time(7, 30))
    safe_mode_active = models.BooleanField(default=False)
    feature_flags = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Player Profile"
        verbose_name_plural = "Player Profiles"

    def __str__(self) -> str:
        return self.display_name or self.user.get_username()

    def get_effective_features(self) -> dict[str, bool]:
        merged = dict(getattr(settings, "LIFEQUEST_DEFAULT_FEATURES", {}))
        for key, value in (self.feature_flags or {}).items():
            merged[key] = bool(value)
        return merged

    def is_feature_enabled(self, feature_name: str) -> bool:
        return self.get_effective_features().get(feature_name, False)
