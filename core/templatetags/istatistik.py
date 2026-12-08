"""
Ziyaretçi sayımı (Umami, kendi sunucumuzda) — ORTAK-ALTYAPI 09.12, İş 5.

UMAMI_URL ya da UMAMI_SITE_ID boşsa betik eklenmez. Umami çerez kullanmaz, IP saklamaz.
Yalnız herkese açık sayfalarda çalışır: hesap, sepet sonrası kişisel sayfalar, panel,
yönetim, depo ve kurye sayılmaz (adreslerinde sipariş numarası gibi bilgiler olabilir).
Sorgu dizesi ve # kısmı gönderilmez; tarayıcıda "izleme" kapalıysa sayılmaz.
"""

from django import template
from django.conf import settings
from django.utils.html import format_html

register = template.Library()

SAYILMAYAN_YOLLAR = ("/hesabim/", "/panel/", "/yonetim/", "/depo/", "/kurye/", "/api/",
                     "/sepet/", "/odeme/", "/bildirim/")


def acik_mi():
    url = getattr(settings, "UMAMI_URL", "")
    return bool(url and url.startswith("https://") and getattr(settings, "UMAMI_SITE_ID", ""))


@register.simple_tag
def istatistik_acik():
    return acik_mi()


@register.simple_tag(takes_context=True)
def umami_betigi(context):
    if not acik_mi():
        return ""
    request = context.get("request")
    yol = getattr(request, "path", "/")
    if any(yol.startswith(onek) for onek in SAYILMAYAN_YOLLAR):
        return ""
    return format_html(
        '<script defer src="{}/script.js" data-website-id="{}" data-exclude-search="true" '
        'data-exclude-hash="true" data-do-not-track="true"></script>',
        settings.UMAMI_URL.rstrip("/"), settings.UMAMI_SITE_ID)
