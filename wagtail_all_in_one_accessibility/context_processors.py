# context_processors.py
"""
Optional (kept for existing installs). New installs do not need it: use the
middleware or the {% aioa_widget %} template tag instead.

Provides AIOA_URL (the widget script URL, EU or non-EU) to every template:
    <script id="aioa-adawidget" src="{{ AIOA_URL }}"></script>
"""

from .aioa import config


def get_widget_url(request=None):
    """
    The widget JS URL (EU or non-EU) for this request's site (or for the first
    registered site when there is no request). The EU flag is the one recorded
    when the domain was registered (AioaDomainRegistration.no_required_eu).
    """
    from .registration import get_no_required_eu

    base = config.AIOA_SCRIPT_URL_EU if get_no_required_eu(request) == 0 else config.AIOA_SCRIPT_URL
    return "%s?colorcode=#%s&token=&position=%s" % (base, config.AIOA_DEFAULT_COLOR, config.AIOA_SCRIPT_POSITION)


def admin_AIOA(request):
    return {"AIOA_URL": get_widget_url(request)}
