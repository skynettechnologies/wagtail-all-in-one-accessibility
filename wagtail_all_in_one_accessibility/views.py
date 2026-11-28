"""
views.py
--------
The "All in One Accessibility" settings page of the Wagtail admin.

  settings_page(request, ...)   GET  the page (templates/wagtail_all_in_one_accessibility/settings/), rendered inside the Wagtail admin layout
  route(request)                POST JSON, used by the page: ?action=<name>

Both are mounted by wagtail_hooks.py (register_admin_urls), so only users who
may open the Wagtail admin reach them (Wagtail checks that), and wagtail_hooks.py
also requires the "change" permission of this package. The POST is
CSRF-protected: the page sends the CSRF token in the X-CSRFToken header.

Route actions (see aioa/skynet_widget.py):
  fetchWidgetSettings  Load settings ({"not_registered": true} for a new website; never registers)
  registerDomain       Register the free widget for a new website (once), with no_required_eu
  getDashboardLink     Dashboard sign-in link (paid plans)
  fetchScanDetails     Accessibility Score tab (paid plans)

The website, admin name and admin email are taken from the request on the
server. Whatever the browser sends for them is ignored, so the page can only
ever read, register or look up the site it is opened on. The one value the
server decides itself is no_required_eu: ipapi.co is called from the server (never from
the browser, so there is no CORS request) when a new website is registered; it is "0" (EU)
or "1" (not EU, also when ipapi.co does not answer).
"""

import logging

from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.templatetags.static import static

from . import registration
from .aioa import config, skynet_widget

logger = logging.getLogger("wagtail_all_in_one_accessibility")

ICON_STATIC_PATH = "wagtail_all_in_one_accessibility/images/icons/aioa-icon-type-%d.svg"

# (value, id, label, css modifier, number of feature tiles in the outline)
WIDGET_SIZES = [
    ("0", "edit-widget-size-regularsize", "Regular Size", "is-regular", 6),
    ("1", "edit-widget-size-oversize", "Oversize", "is-over", 9),
]

# (id, label, locked on the free plan)
TABS = [
    ("appearance", "Appearance Design", False),
    ("paid", "Paid Features", True),
    ("score", "Accessibility Score", True),
]

# Paid Features > custom links: (field name, title, placeholder, icon: SVG inner markup, 24 x 24)
PAID_LINKS = [
    ("statement_link", "Enter custom accessibility statement link",
     "https://www.yourwebsite.com/accessibility-statement",
     '<path d="M9 7h8M9 12h8M9 17h8" /><circle cx="5.5" cy="7" r=".6" fill="currentColor" />'
     '<circle cx="5.5" cy="12" r=".6" fill="currentColor" /><circle cx="5.5" cy="17" r=".6" fill="currentColor" />'),
    ("report_problem_link", "Enter custom report a problem link",
     "https://www.yourwebsite.com/report-a-problem",
     '<path d="M12 4l9 16H3z" /><path d="M12 10v4M12 17v.5" />'),
]

# Paid Features > widget behavior switches: (field name, label)
PAID_TOGGLES = [
    ("widget_leave_page", "Enable External Link Navigation On Widget"),
    ("is_sound_disabled", "Disable Open Close sound on Widget"),
]

# Score card figures: (value field, count field, label, sample value, sample count)
SCORE_STATS = [
    ("violations-pct", "violations-count", "Violations Remediated", "86.36%", "38 / 44"),
    ("alt-pct", "alt-count", "Alt Text Remediated", "0%", "0 / 0"),
    ("pages", "pages-count", "Web Pages Scanned", "13", "13 / 13"),
]


def _slug(value):
    """Element id slug: "top_left" => "top-left", "aioa-extra-small-icon" => "extra-small"."""
    return value.replace("aioa-", "").replace("-icon", "").replace("_", "-")


def _num(value):
    """Plain text for CSS values: never localized ("0.5", not "0,5")."""
    return ("%g" % value)


def _positions():
    """The 3 x 3 position grid; None is the center cell (the website preview)."""
    grid = []
    for pos in config.AIOA_POSITIONS:
        if pos is None:
            grid.append(None)
            continue
        value, label, gx, gy = pos
        grid.append({"value": value, "label": label, "slug": _slug(value), "gx": _num(gx), "gy": _num(gy)})
    return grid


def _admin_details(request):
    """Name and email of the signed-in admin (either may be empty)."""
    user = request.user
    name = (user.get_full_name() or user.get_username() or "").strip()
    return name, (getattr(user, "email", "") or "").strip()


def settings_page(request, route_url):
    """Render the settings page inside the Wagtail admin layout (sidebar, header and theme of the admin)."""
    _, hostname = registration.get_canonical_domain(request)
    name, email = _admin_details(request)

    icons = {"aioa-icon-type-%d" % i: static(ICON_STATIC_PATH % i) for i in range(1, config.AIOA_ICON_TYPE_COUNT + 1)}
    default_icon = icons["aioa-icon-type-1"]

    boot = {
        "domain": hostname,
        "name": name,
        "email": email,
        "icons": icons,
        "defaultColor": config.AIOA_DEFAULT_COLOR,
        "routeUrl": route_url,
        "apiUpdateUrl": config.AIOA_API_BASE + "widget-setting-update-platform",
        "csrfToken": get_token(request),
    }

    context = {
        "boot": boot,
        "asset_version": config.AIOA_ASSET_VERSION,
        "logo_path": config.AIOA_LOGO_PATH,
        "upgrade_url": config.AIOA_UPGRADE_URL,
        "default_color": config.AIOA_DEFAULT_COLOR,
        "default_icon": default_icon,
        "positions": _positions(),
        "icon_sizes": [
            {"value": v, "label": label, "slug": _slug(v), "diameter": d}
            for v, label, d in config.AIOA_ICON_SIZES
        ],
        "preset_colors": [{"hex": h, "name": n} for h, n in config.AIOA_PRESET_COLORS],
        "icon_types": [
            {"n": i, "value": "aioa-icon-type-%d" % i, "url": icons["aioa-icon-type-%d" % i]}
            for i in range(1, config.AIOA_ICON_TYPE_COUNT + 1)
        ],
        "widget_sizes": [
            {"value": v, "id": i, "label": label, "modifier": mod, "tiles": range(tiles)}
            for v, i, label, mod, tiles in WIDGET_SIZES
        ],
        "tabs": [{"id": i, "label": label, "locked": locked} for i, label, locked in TABS],
        "paid_links": [
            {"name": n, "title": t, "placeholder": p, "icon": icon} for n, t, p, icon in PAID_LINKS
        ],
        "paid_toggles": [{"name": n, "label": label} for n, label in PAID_TOGGLES],
        "score_stats": [
            {"value": v, "count": c, "label": label, "sample_value": sv, "sample_count": sc}
            for v, c, label, sv, sc in SCORE_STATS
        ],
    }
    return render(request, "wagtail_all_in_one_accessibility/settings/layout.html", context)


def _register_domain(fields):
    """registerDomain: registers the free widget, then records the outcome (and the EU flag) for the widget script."""
    hostname = fields["url"]
    return skynet_widget.register_domain(
        fields,
        on_registered=lambda url, extra, response: registration.record_registration(hostname, extra, response),
    )


ACTIONS = {
    "fetchWidgetSettings": skynet_widget.fetch_widget_settings,
    "registerDomain": _register_domain,
    "getDashboardLink": skynet_widget.get_dashboard_link,
    "fetchScanDetails": skynet_widget.get_scan_details,
}


def _client_ip(request):
    """IP address of the admin (first X-Forwarded-For entry behind a proxy), only used for the EU check."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (forwarded.split(",")[0].strip() if forwarded else "") or request.META.get("REMOTE_ADDR", "")


def route(request):
    """AJAX router used by the page. Every response is JSON."""
    if request.method != "POST":
        return JsonResponse({"error": "Method Not Allowed."}, status=405)

    handler = ACTIONS.get(request.GET.get("action", "default"))
    if handler is None:
        return JsonResponse({"error": "Unknown action."})

    _, hostname = registration.get_canonical_domain(request)
    name, email = _admin_details(request)
    fields = {
        "url": hostname,
        "username": name,
        "email": email,
        # Only used by registerDomain: "0" (EU) or "1" (not EU)
        "no_required_eu": "1",
    }
    if request.GET.get("action") == "registerDomain":
        fields["no_required_eu"] = skynet_widget.detect_no_required_eu(_client_ip(request))

    try:
        return JsonResponse(handler(fields))
    except Exception:  # never show a stack trace to the browser
        logger.exception("[AIOA] route action %r failed", request.GET.get("action"))
        return JsonResponse({"error": "Something went wrong. Please try again."})
