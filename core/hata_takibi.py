"""
Hata takibi (GlitchTip, Sentry uyumlu) — ORTAK-ALTYAPI 09.12, İş 6.

`SENTRY_DSN` boşsa hiçbir şey yapılmaz. Doluysa hatalar SUNUCU'nun kurduğu GlitchTip'e
gider. KVKK: kişisel veri dışarı çıkmaz.
- `send_default_pii=False`: kullanıcı kimliği, IP ve çerez SDK tarafından eklenmez.
- `before_send` / `before_breadcrumb`: istek gövdesi, çerezler, başlıklar ve sorgu
  dizesi silinir; kalan bütün metinlerde TC, telefon, e-posta ve IBAN maskelenir.
- Yerel değişkenler gönderilmez (`include_local_variables=False`): sipariş satırında
  müşterinin adı adresi olabilir.
- `traces_sample_rate=0`: performans izi yok, yalnız hata.
"""

import re

MASKE = "[gizli]"

# Sıra önemli: IBAN ve TC, telefon kalıbından önce maskelenmeli (rakam dizileri çakışır).
_KALIPLAR = [
    re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.IGNORECASE),        # IBAN
    re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),                                # e-posta
    re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)"),                                    # TC (11 hane)
    re.compile(r"(?<!\d)(?:\+?90[\s-]?|0)?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)"),  # telefon
]


def maskele(metin):
    if not isinstance(metin, str):
        return metin
    for kalip in _KALIPLAR:
        metin = kalip.sub(MASKE, metin)
    return metin


def _derin_maskele(deger, derinlik=0):
    if derinlik > 12:
        return deger
    if isinstance(deger, str):
        return maskele(deger)
    if isinstance(deger, dict):
        return {k: _derin_maskele(v, derinlik + 1) for k, v in deger.items()}
    if isinstance(deger, (list, tuple)):
        return [_derin_maskele(v, derinlik + 1) for v in deger]
    return deger


def olayi_temizle(olay, ipucu=None):
    """Sentry `before_send`: kişisel veri taşıyabilecek her şeyi atar ya da maskeler."""
    istek = olay.get("request")
    if isinstance(istek, dict):
        # Yalnız yöntem ve yol kalır; gövde, çerez, başlık, sorgu dizesi ve ortam gitmez.
        url = istek.get("url") or ""
        olay["request"] = {"method": istek.get("method"), "url": url.split("?", 1)[0]}
    olay.pop("user", None)
    for anahtar in ("extra", "contexts", "tags", "breadcrumbs", "exception", "logentry",
                    "message", "threads"):
        if anahtar in olay:
            olay[anahtar] = _derin_maskele(olay[anahtar])
    # Yığın çerçevelerinde yerel değişken ve kaynak satırları gitmez: dosya adı,
    # işlev ve satır numarası hatayı bulmaya yeter; kod satırında örnek veri olabilir.
    for istisna in (olay.get("exception") or {}).get("values", []) or []:
        for cerceve in ((istisna.get("stacktrace") or {}).get("frames") or []):
            for alan in ("vars", "pre_context", "context_line", "post_context"):
                cerceve.pop(alan, None)
    return olay


def iz_temizle(iz, ipucu=None):
    """Sentry `before_breadcrumb`: SQL ve log izlerindeki metni maskeler."""
    return _derin_maskele(iz)


def kur(dsn, ortam="canli", surum=None):
    """settings.py çağırır. DSN boşsa hiçbir şey yapmaz; döner: açıldı mı."""
    if not dsn:
        return False
    import sentry_sdk
    from sentry_sdk.integrations.django import DjangoIntegration

    sentry_sdk.init(
        dsn=dsn,
        integrations=[DjangoIntegration()],
        environment=ortam,
        release=surum or None,
        send_default_pii=False,
        include_local_variables=False,
        max_request_body_size="never",
        traces_sample_rate=0,
        before_send=olayi_temizle,
        before_breadcrumb=iz_temizle,
    )
    # İnternet tarayan botlar yanlış Host başlığıyla gelir; her biri "hata" olarak
    # GlitchTip'i doldurmasın. Bu bizim hatamız değil, Django zaten 400 dönüyor.
    from sentry_sdk.integrations.logging import ignore_logger
    ignore_logger("django.security.DisallowedHost")
    return True
