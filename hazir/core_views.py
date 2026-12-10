"""
Bostanhane — core görünümleri (views)

Bu dosya `core/views.py` yerine geçer.

Ana sayfa: teslim günleri ve mahalleler.

**Kaldırılan:** burada bir `IlgiFormu` vardı — ziyaretçi e-postasını ve mahallesini
serbest metin olarak bırakıyordu. Yerini `/mahalleme-gelin/` sayfası aldı.

Neden kaldırıldı: eski form **ilçe sormuyordu**. İlçesiz kayıt talep haritasında
bir yere oturmuyor, "nereye talep var" sorusuna cevap vermiyordu. Yeni sayfa
il → ilçe → mahalle soruyor ve resmî mahalleye bağlıyor.

Claude Code 3 Ekim'de şablondan formu çıkardı; bu görünümdeki POST işleyicisi
kullanılmadan duruyordu. Ölü kod yanıltıcıdır: sonradan bakan "demek iki yerden
kayıt açılıyor" diye düşünür.
"""

from django.shortcuts import render

from .models import Gun, Magaza


def ana_sayfa(request):
    """Teslim günleri ve o günlere düşen mahalleler."""
    magaza = Magaza.objects.filter(aktif=True).select_related("il", "ilce").first()
    return render(request, "core/ana_sayfa.html", {
        "magaza": magaza,
        "gunler": gun_gun_mahalleler(magaza),
    })


def gun_gun_mahalleler(magaza):
    """
    Teslim takvimini **gün başlıklı** döndürür:

        [{"ad": "Pazartesi", "mahalleler": [İçerişehir, Müftü, Hamidiye]}, …]

    Ziyaretçinin sorusu "benim günüm hangisi" değil, "bugün nereye gidiyorsunuz".
    Mahalle listesinin yanına gün yazmak yerine günü başlık yapmak bu soruyu
    doğrudan cevaplıyor — ve haftanın tamamı tek bakışta görünüyor.

    Mahalleler `sira` alanına göre dizili geliyor: sıra kurye güzergâhı
    (bkz. ornek_veri.GUN_ROTALARI).
    """
    if magaza is None:
        return []

    hizmetler = (magaza.hizmet_mahalleleri
                 .filter(aktif=True)
                 .select_related("mahalle")
                 .prefetch_related("haftalik_gunler"))

    kova = {}
    for hizmet in hizmetler:
        for kural in hizmet.haftalik_gunler.all():
            if kural.aktif:
                kova.setdefault(kural.gun, []).append(hizmet)

    return [
        {"deger": deger, "ad": ad, "mahalleler": kova[deger]}
        for deger, ad in Gun.choices
        if deger in kova
    ]


# -- CSP raporu ---------------------------------------------------------------
import json as _json
import logging as _logging
from urllib.parse import urlsplit as _urlsplit

from django.http import HttpResponse as _HttpResponse
from django.views.decorators.csrf import csrf_exempt as _csrf_exempt
from django.views.decorators.http import require_POST as _require_POST

_csp_gunlugu = _logging.getLogger("bostanhane.csp")


def _temiz(deger, kalip):
    """Değer kalıba tam uyuyorsa kendisi, uymuyorsa '?'."""
    import re
    deger = str(deger or "")
    return deger if re.fullmatch(kalip, deger) else "?"


@_csrf_exempt          # tarayıcı raporu çerezsiz ve jetonsuz gönderir; uç yalnız günlüğe yazar
@_require_POST
def csp_rapor(request):
    """
    Tarayıcının "bu yükleme kurala uymadı" bildirimi (CSP yalnız-rapor modunda).
    Yalnız kuralın adı ve engellenen kaynağın SUNUCU adı yazılır: tam adres,
    sorgu dizesi ya da sayfa içeriği kişisel veri taşıyabilir, günlüğe girmez.
    """
    if len(request.body) > 8192:
        return _HttpResponse(status=413)
    try:
        rapor = _json.loads(request.body or b"{}").get("csp-report") or {}
    except (ValueError, AttributeError):
        return _HttpResponse(status=400)
    # Rapor dışarıdan gelir: günlüğe yalnız izin verilen karakterler girer, yoksa
    # satır sonu ile sahte günlük satırı eklenebilirdi (log injection).
    kural = _temiz(rapor.get("effective-directive") or rapor.get("violated-directive"), r"[a-z-]{1,40}")
    ham = str(rapor.get("blocked-uri") or "")
    kaynak = _temiz(_urlsplit(ham).netloc or ham.split(":")[0], r"[A-Za-z0-9.-]{1,80}")
    sayfa = _temiz(_urlsplit(str(rapor.get("document-uri") or "")).path, r"/[A-Za-z0-9/._-]{0,80}")
    _csp_gunlugu.warning("CSP ihlali: %s ← %s (sayfa %s)", kural, kaynak, sayfa)
    return _HttpResponse(status=204)
