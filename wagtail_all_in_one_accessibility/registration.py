"""
registration.py
---------------
Domain helpers for the settings page.

The domain itself is registered by the settings page: when an admin opens
"All in One Accessibility" in the Wagtail admin, the page asks the route
(views.py, action fetchWidgetSettings) for the site's settings. A website that
Skynet does not know answers "not_registered"; the page calls the route
action registerDomain once (the server asks ipapi.co whether the admin is in the EU),
which registers the website for the free widget (aioa/skynet_widget.py).

This module only keeps the pieces that belong to the Wagtail / Django side:

  * get_canonical_domain()  which hostname this site is registered under:
                            the request's host, or settings.AIOA_DOMAIN when
                            you set it explicitly (useful behind proxies /
                            internal hostnames)
  * record_registration()   remembers the outcome of registerDomain, with its
                            no_required_eu flag (0 = EU, 1 = not EU), in
                            AioaDomainRegistration
  * get_no_required_eu()    read back by context_processors.admin_AIOA to pick
                            the EU or non-EU widget script
"""

import json
import logging
import os
from urllib.parse import urlparse

logger = logging.getLogger("wagtail_all_in_one_accessibility")


def get_canonical_domain(request):
    """
    Returns (domain_url, hostname): the hostname Skynet keys this site by
    (no scheme, no port) and "https://" + hostname.
    Honours settings.AIOA_DOMAIN ("example.com" or "https://example.com").
    """
    from django.conf import settings

    raw = getattr(settings, "AIOA_DOMAIN", None)
    if raw:
        raw = raw.strip().rstrip("/")
        hostname = urlparse(raw).hostname if "://" in raw else raw.split(":")[0]
    else:
        hostname = urlparse(request.build_absolute_uri()).hostname
    hostname = (hostname or "").lower()
    return f"https://{hostname}", hostname


def record_registration(hostname, extra, response):
    """
    Store the outcome of an add-user-domain call (registerDomain): the EU flag
    is what context_processors.admin_AIOA reads later. Never raises.
    `response` is the decoded JSON answer, or None when the API was not reached.
    """
    try:
        from django.utils import timezone

        from .models import AioaDomainRegistration

        now = timezone.now()
        defaults = {
            "attempts": 1,
            "last_attempt_at": now,
            "no_required_eu": (extra or {}).get("no_required_eu", 1),
        }
        if response is not None:
            defaults.update(registered=True, registered_at=now)
        AioaDomainRegistration.objects.update_or_create(domain=hostname, defaults=defaults)
        from .middleware import clear_cache
        clear_cache()  # so the widget script URL follows the new EU flag at once
        logger.info("[AIOA] add-user-domain %s for %s", "answered" if response is not None else "not reached", hostname)
    except Exception as e:  # recording must never break the settings page
        hint = ""
        if "no such table" in str(e) or "does not exist" in str(e) or "doesn't exist" in str(e):
            hint = " -> the database table is missing: run `python manage.py migrate`"
        logger.warning("[AIOA] Could not record the registration of %s: %s%s", hostname, e, hint)


def _legacy_no_required_eu(hostname):
    """
    Versions of this package before the settings page recorded each registered
    domain in a JSON flag file (BASE_DIR/.aioa_registered.json, or inside the
    package folder). Sites that were registered back then have no
    AioaDomainRegistration row, so their EU flag is read from that file instead
    of silently falling back to the non-EU script. Returns None when the file
    has nothing usable.
    """
    paths = []
    try:
        from django.conf import settings

        if hasattr(settings, "BASE_DIR"):
            paths.append(os.path.join(str(settings.BASE_DIR), ".aioa_registered.json"))
    except Exception:
        pass
    paths.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".accessibility_api_called.json"))

    for path in paths:
        try:
            with open(path, "r") as f:
                data = json.load(f)
            domains = data.get("domains", {}) if isinstance(data, dict) else {}
            entries = [domains[hostname]] if hostname in domains else list(domains.values())
            for info in entries:
                if isinstance(info, dict) and info.get("status_code") == 200 and "no_required_eu" in info:
                    return int(info["no_required_eu"])
        except Exception:
            continue
    return None


def get_no_required_eu(request):
    """
    1 = non-EU script, 0 = EU script. Read from the registration row of this
    request's domain, else any registered row, else the flag file of earlier
    versions, else the non-EU default.
    """
    hostname = ""
    try:
        from .models import AioaDomainRegistration

        row = None
        if request is not None:
            _, hostname = get_canonical_domain(request)
            row = AioaDomainRegistration.objects.filter(domain=hostname, registered=True).first()
        row = row or AioaDomainRegistration.objects.filter(registered=True).first()
        if row is not None:
            return row.no_required_eu
    except Exception:
        pass

    legacy = _legacy_no_required_eu(hostname)
    return legacy if legacy is not None else 1
