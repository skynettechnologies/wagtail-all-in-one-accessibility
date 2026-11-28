# wagtail_hooks.py
"""
Wires the "All in One Accessibility" settings page into the Wagtail admin.

  * register_admin_urls   the page   /admin/all-in-one-accessibility/
                          its AJAX route  /admin/all-in-one-accessibility/route/
  * register_admin_menu_item   the top-level sidebar entry that opens the page
  * register_permissions  lists the package's "change" permission in the
                          Wagtail group editor (Settings section), so editors
                          other than superusers can be allowed to open the page
  * register_icons        the sidebar icon

The widget settings live at Skynet and are read and saved from the page, so
the AllInOneAccessibility model is no longer a Wagtail setting (no
@register_setting, no form); it is only kept for existing installs.
"""

from django.contrib.auth.models import Permission
from django.http import JsonResponse
from django.urls import path, reverse
from django.utils.text import capfirst

from wagtail import hooks
from wagtail.admin.menu import MenuItem

from . import views

PERMISSION = "wagtail_all_in_one_accessibility.change_allinoneaccessibility"


def _can_change(user):
    return user.is_active and user.has_perm(PERMISSION)


# ---------------------------------------------------------------------------
# Admin URLs
# ---------------------------------------------------------------------------


def settings_view(request):
    """The settings page (GET)."""
    if not _can_change(request.user):
        from wagtail.admin.auth import permission_denied

        return permission_denied(request)
    return views.settings_page(
        request,
        route_url=reverse("wagtail_all_in_one_accessibility_route"),
    )


def route_view(request):
    """AJAX router of the page (JSON)."""
    if not _can_change(request.user):
        return JsonResponse({"error": "You do not have permission to change these settings."}, status=403)
    return views.route(request)


@hooks.register("register_admin_urls")
def register_aioa_admin_urls():
    return [
        path(
            "all-in-one-accessibility/",
            settings_view,
            name="wagtail_all_in_one_accessibility",
        ),
        path(
            "all-in-one-accessibility/route/",
            route_view,
            name="wagtail_all_in_one_accessibility_route",
        ),
    ]


# ---------------------------------------------------------------------------
# Sidebar entry
# ---------------------------------------------------------------------------


class AllInOneAccessibilityMenuItem(MenuItem):
    def is_shown(self, request):
        return _can_change(request.user)


@hooks.register("register_admin_menu_item")
def register_aioa_admin_menu_item():
    from .models import AllInOneAccessibility

    return AllInOneAccessibilityMenuItem(
        capfirst(AllInOneAccessibility._meta.verbose_name),
        reverse("wagtail_all_in_one_accessibility"),
        name="all-in-one-accessibility",
        icon_name="accessibility",
        order=9001,  # just after core items (Pages/Images/Documents/Reports), before Settings (10000)
    )


# ---------------------------------------------------------------------------
# Permission, icon
# ---------------------------------------------------------------------------


@hooks.register("register_permissions")
def register_aioa_permissions():
    return Permission.objects.filter(
        content_type__app_label="wagtail_all_in_one_accessibility",
        content_type__model="allinoneaccessibility",
        codename="change_allinoneaccessibility",
    )


@hooks.register("register_icons")
def register_icons(icons):
    return icons + ["wagtail_all_in_one_accessibility/accessibility.svg"]
