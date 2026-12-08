"""
Bostanhane — tarayıcı bildirimi (Web Push / VAPID). ORTAK-ALTYAPI 09.12, İş 1.

Kurallar (SMS'teki gibi):
- `settings.WEB_PUSH_ACIK` yanlışsa (VAPID anahtarları boş) hiçbir şey yapılmaz.
- Hiçbir işlev istisna fırlatmaz: bildirim siparişin yan etkisidir, şartı değil.
- İçerikte kişisel veri yok: ad, adres, telefon, tutar yazılmaz. Yalnız kısa bir
  cümle ve sitedeki sayfanın bağlantısı. Tarayıcı firmasının sunucusundan geçiyor;
  oraya müşteri bilgisi gitmesin.
- Tarayıcı aboneliği bıraktıysa (404/410) kayıt silinir.
"""

import json
import logging
import re

from django.conf import settings
from django.utils import timezone

from .models import Bildirim, PushAbonelik

kayit = logging.getLogger(__name__)

# Müşteriye giden sipariş durumları. Metin sabit ve kişisel veri içermiyor.
SIPARIS_METINLERI = {
    Bildirim.Tur.SIPARIS_ALINDI: "Siparişiniz alındı.",
    Bildirim.Tur.GUN_KESILDI: "Siparişiniz kesinleşti.",
    Bildirim.Tur.URUN_BULUNAMADI: "Siparişinizde bir değişiklik var.",
    Bildirim.Tur.YOLA_CIKTI: "Siparişiniz yola çıktı.",
    Bildirim.Tur.TESLIM_EDILDI: "Siparişiniz teslim edildi.",
    Bildirim.Tur.SIPARIS_IPTAL: "Siparişiniz iptal edildi.",
    Bildirim.Tur.TALEP_KARARI: "Bildiriminiz yanıtlandı.",
}


def acik_mi():
    return bool(getattr(settings, "WEB_PUSH_ACIK", False))


# Sunucumuz abonelik adresine istek atıyor. Adres serbest olsaydı kötü niyetli biri
# iç ağdaki bir adresi "abonelik" diye verip sunucuya istek attırabilirdi (SSRF).
# Bu yüzden yalnız tarayıcı firmalarının bilinen push sunucuları kabul ediliyor.
IZINLI_PUSH_SUNUCULARI = (
    "fcm.googleapis.com",                    # Chrome, Edge (Android), Opera, Samsung
    "updates.push.services.mozilla.com",     # Firefox
    "web.push.apple.com",                    # Safari (iPhone ana ekran, Mac)
)
IZINLI_PUSH_SONEKLERI = (".push.apple.com", ".notify.windows.com")   # Edge masaüstü
KISI_BASINA_EN_COK_ABONELIK = 10


# Katı kalıp: https, küçük harf sunucu adı (yalnız a-z 0-9 . -), isteğe bağlı :443,
# sonra yalnız görünür ASCII yol. Ters bölü, boşluk, kontrol karakteri, "@" ve
# sunucu kısmında "%" geçemez — iki ayrıştırıcının adresi farklı okuması
# (parser differential) bu yolla engellenir.
_UC_KALIBI = re.compile(r"^https://([a-z0-9.-]+)(?::443)?(/[!-~]*)?$")


def uc_adresi_gecerli_mi(uc_adresi):
    from urllib.parse import urlsplit
    if not isinstance(uc_adresi, str) or "\\" in uc_adresi:
        return False
    eslesme = _UC_KALIBI.match(uc_adresi)
    if not eslesme:
        return False
    sunucu = eslesme.group(1)
    if "@" in uc_adresi.split("/", 3)[2]:
        return False
    # Üç okuma aynı sunucuyu söylemeli: kalıp, urlsplit ve gönderimi yapan
    # requests/urllib3'ün kendi ayrıştırıcısı.
    try:
        from urllib3.util import parse_url
        if urlsplit(uc_adresi).hostname != sunucu or (parse_url(uc_adresi).host or "").lower() != sunucu:
            return False
    except Exception:
        return False
    return sunucu in IZINLI_PUSH_SUNUCULARI or sunucu.endswith(IZINLI_PUSH_SONEKLERI)


def abone_kaydet(kullanici, uc_adresi, p256dh, auth):
    """
    Aboneliği kaydeder ya da başka kullanıcıdan devralır (aynı tarayıcı, yeni giriş).
    Bilinmeyen push sunucusu reddedilir (ValueError). Kişi başına sınır aşılırsa
    en eski abonelik bırakılır.
    """
    if not uc_adresi_gecerli_mi(uc_adresi):
        raise ValueError("Bilinmeyen bildirim sunucusu.")
    fazla = (PushAbonelik.objects.filter(kullanici=kullanici).exclude(uc_adresi=uc_adresi)
             .order_by("-guncellendi").values_list("pk", flat=True)[KISI_BASINA_EN_COK_ABONELIK - 1:])
    PushAbonelik.objects.filter(pk__in=list(fazla)).delete()
    abonelik, _ = PushAbonelik.objects.update_or_create(
        uc_adresi=uc_adresi,
        defaults={"kullanici": kullanici, "p256dh": p256dh, "auth": auth})
    return abonelik


def abonelik_birak(kullanici, uc_adresi):
    return PushAbonelik.objects.filter(kullanici=kullanici, uc_adresi=uc_adresi).delete()[0]


def kullanicilara_gonder(kullanicilar, baslik, metin, url="/"):
    """
    Verilen kullanıcıların bütün aboneliklerine gönderir. **Asla istisna fırlatmaz.**
    Dönen: başarılı gönderim sayısı.
    """
    if not acik_mi():
        return 0
    try:
        return _gonder(kullanicilar, baslik, metin, url)
    except Exception:
        kayit.exception("Tarayıcı bildirimi gönderilemedi")
        return 0


def _gonder(kullanicilar, baslik, metin, url):
    from pywebpush import WebPushException, webpush

    yuk = json.dumps({"baslik": baslik, "metin": metin, "url": url}, ensure_ascii=False)
    sayi = 0
    for abonelik in PushAbonelik.objects.filter(kullanici__in=kullanicilar):
        try:
            webpush(
                subscription_info={"endpoint": abonelik.uc_adresi,
                                   "keys": {"p256dh": abonelik.p256dh, "auth": abonelik.auth}},
                data=yuk,
                vapid_private_key=settings.VAPID_PRIVATE_KEY,
                vapid_claims={"sub": settings.VAPID_SUBJECT},
                ttl=60 * 60 * 12,
                timeout=10,
            )
        except WebPushException as hata:
            durum = getattr(getattr(hata, "response", None), "status_code", None)
            if durum in (404, 410):
                # Tarayıcı aboneliği bırakmış; bir daha denemenin anlamı yok.
                abonelik.delete()
            else:
                # Uç adresi loglanmaz (tarayıcıyı tanımlayan bir kimlik sayılabilir).
                kayit.warning("Push gönderilemedi (durum %s)", durum)
            continue
        except Exception:
            kayit.warning("Push gönderilemedi", exc_info=True)
            continue
        abonelik.son_basari = timezone.now()
        abonelik.save(update_fields=["son_basari", "guncellendi"])
        sayi += 1
    return sayi


def siparis_bildir(siparis, tur):
    """Müşteriye sipariş durumu. Metni olmayan tür (ör. kesim yaklaştı) gönderilmez."""
    if not acik_mi() or siparis.uye_id is None:
        return 0
    metin = SIPARIS_METINLERI.get(tur)
    if metin is None:
        return 0
    try:
        from django.urls import reverse
        url = reverse("siparis_detay", args=[siparis.numara])
    except Exception:
        url = "/"
    if siparis.test_siparisi:
        metin = f"[DENEME] {metin}"      # SMS'teki gibi: prova mesajı gerçeğiyle karışmasın
    return kullanicilara_gonder([siparis.uye], "Bostanhane", metin, url)


def kuryelere_yeni_teslim(siparis):
    """Siparişin mağazasındaki aktif kuryelere: yeni teslim hazır."""
    if not acik_mi():
        return 0
    try:
        from hesaplar.models import Kullanici, Rol
        kuryeler = Kullanici.objects.filter(rol=Rol.KURYE, magaza_id=siparis.magaza_id,
                                            is_active=True)
        return kullanicilara_gonder(kuryeler, "Bostanhane kurye", "Yeni teslim hazır.",
                                    "/kurye/")
    except Exception:
        kayit.exception("Kurye bildirimi gönderilemedi")
        return 0
