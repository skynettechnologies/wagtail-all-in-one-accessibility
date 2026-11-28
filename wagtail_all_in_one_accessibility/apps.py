import logging

from django.apps import AppConfig
from django.db.models.signals import post_migrate

logger = logging.getLogger(__name__)

# Canonical defaults (single source of truth), mirrors the model field defaults.
AIOA_DEFAULTS = {
    "aioa_color_code": "420083",
    "enable_widget_icon_position": False,
    "to_the_right_px": 20,
    "to_the_right": "to_the_left",
    "to_the_bottom_px": 20,
    "to_the_bottom": "to_the_bottom",
    "aioa_place": "bottom_right",
    "aioa_size": "oversize",
    "aioa_icon_type": "aioa-icon-type-1",
    "enable_icon_custom_size": False,
    "aioa_size_value": 50,
    "aioa_icon_size": "aioa-default-icon",
}


class WagtailAllInOneAccessibilityConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "wagtail_all_in_one_accessibility"
    verbose_name = "All in One Accessibility"

    def ready(self):
        # Make sure a settings row always exists once migrations have run.
        post_migrate.connect(_ensure_default_settings, sender=self)
        # NOTE: domain registration (add-user-domain) is NOT done here. It
        # happens when an admin opens the settings page (views.route, action
        # registerDomain -> aioa/skynet_widget.register_domain).


def _ensure_default_settings(sender, **kwargs):
    """
    Runs after every `manage.py migrate`.

    Keeps the legacy settings row in place (the settings page itself stores
    nothing locally -- the widget settings live at Skynet). It never
    overwrites an existing row.
    """
    try:
        from .models import AllInOneAccessibility
        if not AllInOneAccessibility.objects.exists():
            AllInOneAccessibility.objects.create(**AIOA_DEFAULTS)
            logger.info("[AIOA] Default settings row created by post_migrate signal.")
    except Exception as exc:
        logger.warning("[AIOA] Could not ensure default settings: %s", exc)
