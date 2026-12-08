"""
Tarayıcı bildirimi uçları (ORTAK-ALTYAPI 09.12, İş 1).

Özellik kapalıyken (VAPID boş) uçlar 404 döner: kapalı bir özellik dışarıdan
görünmesin. Abone olmak için giriş gerekir; abonelik kişiye bağlanıyor.
"""

import json

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, HttpResponseBadRequest, JsonResponse
from django.template.loader import render_to_string
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from . import push


def _acik_degilse_404():
    if not push.acik_mi():
        raise Http404


@login_required
@require_POST
def abone_ol(request):
    _acik_degilse_404()
    try:
        veri = json.loads(request.body.decode("utf-8"))
        uc = str(veri["endpoint"])
        anahtarlar = veri["keys"]
        p256dh, auth = str(anahtarlar["p256dh"]), str(anahtarlar["auth"])
    except (ValueError, KeyError, TypeError):
        return HttpResponseBadRequest("Abonelik bilgisi okunamadı.")
    # Yalnız https uç adresi: tarayıcı firmalarının push sunucuları hep https.
    if not uc.startswith("https://") or len(uc) > 500 or len(p256dh) > 200 or len(auth) > 100:
        return HttpResponseBadRequest("Abonelik bilgisi geçersiz.")
    push.abone_kaydet(request.user, uc, p256dh, auth)
    return JsonResponse({"tamam": True})


@login_required
@require_POST
def abonelik_birak(request):
    _acik_degilse_404()
    try:
        uc = str(json.loads(request.body.decode("utf-8"))["endpoint"])
    except (ValueError, KeyError, TypeError):
        return HttpResponseBadRequest("Abonelik bilgisi okunamadı.")
    push.abonelik_birak(request.user, uc)
    return JsonResponse({"tamam": True})


@never_cache
def service_worker(request):
    """
    Kök kapsamlı (/) service worker. Yalnız push ve bildirime tıklama işler; sayfa
    isteklerine (fetch) karışmaz, önbellek tutmaz. Telefon panelinin kendi SW'si
    (/panel/) ayrı ve dokunulmadı.
    """
    _acik_degilse_404()
    return HttpResponse(render_to_string("bildirim/push-sw.js"),
                        content_type="application/javascript; charset=utf-8")
