"""
Robot koruması (Cloudflare Turnstile) — ORTAK-ALTYAPI 09.12, İş 4.

TURNSTILE_SITE_KEY ya da TURNSTILE_SECRET_KEY boşsa kapalı: kutu görünmez,
denetim yapılmaz. Açıkken herkese açık formlarda (kayıt, giriş, mahallemize gelin)
gönderimde Cloudflare'e sorulur.

Cloudflare'e ulaşılamazsa form ENGELLENMEZ, log düşülür: Cloudflare'in bir arızası
yüzünden müşterimiz giriş yapamaz hale gelmesin. Robot zaten aynı anda o arızayı
denk getiremez; denetim yalnız gerçekten "başarısız" cevabında durdurur.

KVKK: Cloudflare'e yalnız kutunun ürettiği jeton gider; IP adresini biz göndermiyoruz
(remoteip isteğe bağlı, kullanılmıyor). Mobil uygulama API'si bu denetimin dışında:
uygulamada tarayıcı kutusu yok.
"""

import logging

from django.conf import settings

logger = logging.getLogger(__name__)

DOGRULAMA_ADRESI = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
ALAN = "cf-turnstile-response"
HATA_METNI = ("Robot denetimi tamamlanmadı. Formun altındaki kutucuğun onay almasını "
              "bekleyip tekrar gönderin.")


def acik_mi():
    return bool(getattr(settings, "TURNSTILE_SITE_KEY", "") and
                getattr(settings, "TURNSTILE_SECRET_KEY", ""))


def dogrula(request):
    """True: geçebilir (kapalı, doğrulandı ya da Cloudflare'e ulaşılamadı). False: robot."""
    if not acik_mi():
        return True
    jeton = (request.POST.get(ALAN) or "").strip()
    if not jeton or len(jeton) > 2048:
        return False
    import requests
    try:
        cevap = requests.post(DOGRULAMA_ADRESI, timeout=5, data={
            "secret": settings.TURNSTILE_SECRET_KEY, "response": jeton})
        cevap.raise_for_status()
        veri = cevap.json()
    except (requests.RequestException, ValueError) as hata:
        logger.warning("Turnstile doğrulamasına ulaşılamadı, form engellenmedi: %s",
                       type(hata).__name__)
        return True
    if veri.get("success") is True:
        return True
    logger.info("Turnstile reddetti: %s", ",".join(veri.get("error-codes") or []))
    return False


def robot_mu(request):
    """Görünüm kısayolu: POST geldiyse ve denetimi geçemediyse True."""
    return request.method == "POST" and not dogrula(request)


def ilk_degerler(request, haric=("sifre", "sifre1", "sifre2", "password", "csrfmiddlewaretoken", ALAN)):
    """Reddedilen formu boşaltmadan geri göstermek için (şifreler hariç)."""
    return {k: v for k, v in request.POST.items() if k not in haric}
