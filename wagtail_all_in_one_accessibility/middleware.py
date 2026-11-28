"""
middleware.py
-------------
Adds the widget <script> to every public HTML page automatically, so there is no
template to edit and no context processor to configure:

    MIDDLEWARE = [
        # ...
        "wagtail_all_in_one_accessibility.middleware.AccessibilityWidgetMiddleware",
    ]

Pages that already contain the widget script (for example because the tag was
added to base.html by hand in an earlier version) are left untouched, so
upgrading never loads the widget twice.

Troubleshooting: set the "wagtail_all_in_one_accessibility" logger to DEBUG to see why a page was
skipped (status code, content type, admin page, no </body>, ...).
"""

import gzip
import logging
import re
import time

from .context_processors import get_widget_url

logger = logging.getLogger("wagtail_all_in_one_accessibility")

SCRIPT_ID = "aioa-adawidget"
_CACHE_SECONDS = 300
_cache = {}  # host -> (url, time)
_BODY_CLOSE = re.compile(rb"</body\s*>", re.IGNORECASE)
# A widget tag added by hand, e.g. <script id="aioa-adawidget" src="{{ AIOA_URL }}"></script>
_OLD_TAG = re.compile(rb"<script\b[^>]*\bid=[\"']aioa-adawidget[\"'][^>]*>\s*</script\s*>", re.IGNORECASE)
_REAL_SRC = re.compile(rb"\bsrc=[\"']\s*(https?:)?//", re.IGNORECASE)


def clear_cache():
    _cache.clear()


def _cached_widget_url(request):
    """get_widget_url() reads the database; do it at most once every few minutes per host."""
    host = request.get_host()
    now = time.monotonic()
    hit = _cache.get(host)
    if hit is None or now - hit[1] > _CACHE_SECONDS:
        hit = (get_widget_url(request), now)
        _cache[host] = hit
    return hit[0]


def _in_admin(request):
    """True for Wagtail admin / Django admin pages (not when one is mounted at the site root)."""
    from django.urls import reverse

    for name in ("wagtailadmin_home", "admin:index"):
        try:
            root = reverse(name)
        except Exception:
            continue
        if root != "/" and request.path.startswith(root):
            return True
    return False


def _skip_reason(request, response):
    if getattr(response, "streaming", False):
        return "streaming response"
    if response.status_code != 200:
        return "status %s" % response.status_code
    if "text/html" not in response.get("Content-Type", ""):
        return "content type %r" % response.get("Content-Type", "")
    if _in_admin(request):
        return "admin page"
    return None


class AccessibilityWidgetMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        try:
            self._inject(request, response)
        except Exception:  # the widget must never break a page
            logger.exception("[AIOA] could not add the widget script to %s", request.path)
        return response

    def _inject(self, request, response):
        reason = _skip_reason(request, response)
        if reason:
            logger.debug("[AIOA] %s skipped: %s", request.path, reason)
            return

        encoding = (response.get("Content-Encoding") or "").lower()
        content = response.content
        if encoding == "gzip":  # the middleware sits above GZipMiddleware
            content = gzip.decompress(content)
        elif encoding:
            logger.debug("[AIOA] %s skipped: Content-Encoding %s", request.path, encoding)
            return

        old_tags = _OLD_TAG.findall(content)
        if any(_REAL_SRC.search(tag) for tag in old_tags):
            logger.debug("[AIOA] %s skipped: script already on the page", request.path)
            return
        if old_tags:
            # A hand-written tag whose src is empty (the context processor is not
            # enabled, so {{ AIOA_URL }} renders nothing) would never load: replace it.
            logger.debug("[AIOA] %s has a widget tag with an empty src: replacing it", request.path)
            content = _OLD_TAG.sub(b"", content)
        elif SCRIPT_ID.encode() in content:
            logger.debug("[AIOA] %s skipped: unrecognised widget tag on the page", request.path)
            return

        matches = list(_BODY_CLOSE.finditer(content))
        if not matches:
            logger.debug("[AIOA] %s skipped: no </body> found", request.path)
            return
        index = matches[-1].start()

        tag = ('<script id="%s" src="%s"></script>' % (SCRIPT_ID, _cached_widget_url(request))).encode()
        content = content[:index] + tag + content[index:]
        if encoding == "gzip":
            content = gzip.compress(content)

        response.content = content
        if response.has_header("Content-Length"):
            response["Content-Length"] = str(len(content))
