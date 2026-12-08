from django import template
from django.conf import settings
from django.utils.html import format_html

from core import turnstile

register = template.Library()


@register.simple_tag
def turnstile_acik():
    return turnstile.acik_mi()


@register.simple_tag
def turnstile_kutusu():
    """Form içine konur. Kapalıyken hiçbir şey basmaz (Cloudflare betiği de yüklenmez)."""
    if not turnstile.acik_mi():
        return ""
    return format_html(
        '<div class="cf-turnstile" data-sitekey="{}" data-language="tr" data-theme="light" '
        'style="margin:10px 0"></div>'
        '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>',
        settings.TURNSTILE_SITE_KEY)
