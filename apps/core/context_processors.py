"""Template context processors exposing LIFE QUEST currency and modular feature flags."""

from django.conf import settings


def lifequest_globals(request):
    features = dict(getattr(settings, "LIFEQUEST_DEFAULT_FEATURES", {}))
    safe_mode = False
    if request.user.is_authenticated and hasattr(request.user, "player_profile"):
        profile = request.user.player_profile
        features = profile.get_effective_features()
        safe_mode = profile.safe_mode_active

    return {
        "currency_name": getattr(settings, "LIFEQUEST_CURRENCY_NAME", "Shadow Points"),
        "currency_symbol": getattr(settings, "LIFEQUEST_CURRENCY_SYMBOL", "SP"),
        "lq_features": features,
        "lq_safe_mode": safe_mode,
    }
