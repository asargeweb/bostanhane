"""
Giriş deneme sınırı (12.12 gece turu, SUNUCU onayı).

Web (/giris/), mobil (/api/v1/giris/) ve yönetim paneli (/yonetim/) girişinin
hepsi `authenticate()` üzerinden geçtiği için sınır kimlik doğrulama arka ucunda:
tek yerde, üç kapıyı birden tutar.

Kurallar:
- Numara başına 15 dakikada 5 başarısız deneme; sonra pencere bitene kadar
  bekletme. Kalıcı kilit yok: kötü niyetli biri başkasının numarasını yazarak
  müşteriyi kalıcı olarak kilitleyemesin.
- IP başına dakikada 20 deneme (başarılı ya da başarısız).
- Başarılı giriş numaranın sayacını sıfırlar.
- Sayaç kayıtlı olmayan numaralarda da tutulur ve mesaj geneldir: "bu numara
  kayıtlı mı" sorusunun cevabı sızmasın.

Sayaçlar paylaşılan önbellekte ("giris" takma adı, veritabanı tablosu): gunicorn
işçileri ayrı süreç, LocMem'de her işçi kendi sayacını tutardı. Tablo yoksa
(`createcachetable` çalışmamışsa) giriş kapanmaz, sınır devre dışı kalır ve
günlüğe uyarı düşer — güvenlik önlemi siteyi kilitlememeli.

Anahtarlarda numara ve IP açık yazılmaz, SECRET_KEY ile HMAC'lenir (KVKK).
"""

import hashlib
import hmac
import logging
import time

from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.core.cache import caches
from django.core.exceptions import PermissionDenied
from django.db import transaction

from .models import telefon_duzelt

log = logging.getLogger("bostanhane.guvenlik")

NUMARA_SINIRI, NUMARA_PENCERESI = 5, 15 * 60
IP_SINIRI, IP_PENCERESI = 20, 60
SINIR_METNI = "Çok fazla giriş denemesi yapıldı. Lütfen 15 dakika sonra tekrar deneyin."

# Caddy önde; REMOTE_ADDR onun adresi. Caddy dışarıdan gelen X-Forwarded-For'a
# güvenmiyor, gerçek istemci adresini tek değer olarak yazıyor (SUNUCU, 12.12).
# Yalnızca istek gerçekten yerel vekilden geldiyse o başlığa bakılır; doğrudan
# gelen biri başlığı uydurarak kendine yeni IP veremesin.
GUVENILIR_VEKILLER = {"127.0.0.1", "::1"}


def _ip_sinirina_tabi(ip):
    """
    Başlıksız yerel adres (vekilin kendisi) IP sınırına girmez: canlıda her istek
    Caddy'den X-Forwarded-For ile gelir; başlıksız 127.0.0.1 ancak sunucunun içinden
    gelir (deneme, komut). Numara sınırı onlarda da geçerli.
    """
    return bool(ip) and ip not in GUVENILIR_VEKILLER


def istemci_ip(request):
    adres = (request.META.get("REMOTE_ADDR") or "") if request is not None else ""
    if adres in GUVENILIR_VEKILLER:
        ileten = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if ileten:
            # Birden çok değer gelirse en sağdaki, vekilin kendi yazdığıdır.
            return ileten.split(",")[-1].strip() or adres
    return adres


def _anahtar(tur, deger):
    ozet = hmac.new(settings.SECRET_KEY.encode(), f"{tur}:{deger}".encode(),
                    hashlib.sha256).hexdigest()[:40]
    return f"giris:{tur}:{ozet}"


def _onbellek():
    return caches["giris"]


def _guvenli(islev, varsayilan):
    """Önbellek hatası girişi bozmasın. Savepoint: dış işlem varsa zehirlenmesin."""
    try:
        with transaction.atomic():
            return islev()
    except Exception as hata:  # tablo yok, veritabanı meşgul...
        log.warning("Giriş sınırı devre dışı (önbellek hatası): %s", type(hata).__name__)
        return varsayilan


def _sayi(anahtar):
    """Pencere içindeki sayı; pencere bittiyse 0."""
    kayit = _onbellek().get(anahtar)
    if not kayit or kayit[1] <= time.time():
        return 0
    return kayit[0]


def _artir(anahtar, pencere):
    """Sayacı bir artırır. Pencere ilk denemede başlar ve uzamaz (incr süreyi sıfırlardı)."""
    simdi = time.time()
    kayit = _onbellek().get(anahtar)
    if not kayit or kayit[1] <= simdi:
        kayit = (0, simdi + pencere)
    kayit = (kayit[0] + 1, kayit[1])
    _onbellek().set(anahtar, kayit, timeout=max(1, int(kayit[1] - simdi) + 1))


def _numara(telefon):
    return telefon_duzelt(telefon) or str(telefon or "")[:40]


def sinirda_mi(request, telefon):
    """Bu deneme yapılmadan durdurulmalı mı? (sayacı artırmaz)"""
    def bak():
        if _sayi(_anahtar("numara", _numara(telefon))) >= NUMARA_SINIRI:
            return True
        ip = istemci_ip(request)
        return _ip_sinirina_tabi(ip) and _sayi(_anahtar("ip", ip)) >= IP_SINIRI
    return _guvenli(bak, False)


def deneme_yazildi(request, telefon, basarili):
    def yaz():
        ip = istemci_ip(request)
        if _ip_sinirina_tabi(ip):
            _artir(_anahtar("ip", ip), IP_PENCERESI)
        numara = _anahtar("numara", _numara(telefon))
        if basarili:
            _onbellek().delete(numara)
        else:
            _artir(numara, NUMARA_PENCERESI)
    _guvenli(yaz, None)


class SinirliGirisArkaUcu(ModelBackend):
    """ModelBackend + deneme sınırı. Sınırdaysa şifreye hiç bakılmaz."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None:
            username = kwargs.get("telefon")
        if username is None or password is None:
            return None
        if sinirda_mi(request, username):
            log.warning("Giriş sınırı aşıldı (IP %s)", istemci_ip(request) or "-")
            # PermissionDenied: Django öteki arka uçlara geçmeden None döner.
            raise PermissionDenied(SINIR_METNI)
        kullanici = super().authenticate(request, username=username, password=password, **kwargs)
        deneme_yazildi(request, username, basarili=kullanici is not None)
        return kullanici
