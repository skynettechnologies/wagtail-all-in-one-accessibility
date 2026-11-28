import logging

from django import template
from django.utils.html import format_html

from ..context_processors import get_widget_url

logger = logging.getLogger("wagtail_all_in_one_accessibility")
register = template.Library()


@register.simple_tag(takes_context=True)
def aioa_widget(context):
    """
    {% load accessibility_tags %}{% aioa_widget %}

    Renders the widget <script>. Only needed if you prefer a template tag to the
    middleware. It works with or without `request` in the template context.
    """
    request = context.get("request")
    try:
        url = get_widget_url(request)
    except Exception:
        logger.exception("[AIOA] could not build the widget script URL")
        return ""
    return format_html('<script id="aioa-adawidget" src="{}"></script>', url)
