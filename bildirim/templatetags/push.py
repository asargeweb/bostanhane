"""Şablonlarda "Bildirim al" düğmesi. Özellik kapalıysa hiçbir şey çizilmez."""

from django import template
from django.conf import settings

from bildirim import push as _push

register = template.Library()


@register.simple_tag
def push_acik():
    return _push.acik_mi()


@register.inclusion_tag("bildirim/_push_dugme.html", takes_context=True)
def push_dugmesi(context, aciklama=""):
    request = context.get("request")
    goster = (_push.acik_mi() and request is not None and request.user.is_authenticated)
    return {"goster": goster, "anahtar": settings.VAPID_PUBLIC_KEY if goster else "",
            "aciklama": aciklama, "csrf_token": context.get("csrf_token")}
