"""
Giriş deneme sınırı (12.12 gece turu, SUNUCU onayı).

Web (/giris/), mobil (/api/v1/giris/) ve yönetim paneli (/yonetim/) girişinin
hepsi `authenticate()` üzerinden geçtiği için sınır kimlik doğrulama arka ucunda:
tek yerde, üç kapıyı birden tutar.

Kurallar:
- Aynı numaraya aynı IP'den 15 dakikada 5 deneme; sonra pencere bitene kadar
  bekletme. Engel numara+IP çiftinde: kötü niyetli biri başkasının numarasına
  yanlış şifre yazarak müşteriyi kendi bağlantısından kilitleyemesin (güvenlik
  incelemesi, 12.12). Kalıcı kilit yok.
- Numara başına, IP'den bağımsız, 15 dakikada 50 deneme: çok adresten dağıtık
  tahmin. Bu eşik yüksek tutuldu; aşılırsa günlüğe ayrıca yazılır.
- IP başına dakikada 20 deneme (başarılı ya da başarısız).
- Deneme şifreye bakılmadan ÖNCE sayılır ve sınır artırılan değere göre
  denetlenir: şifre denetimi ~0,3 sn sürer, sonradan sayılsaydı aynı anda gelen
  istekler sınırı aşardı. Kalan yarış penceresi önbellek okuma-yazma arası (ms).
- Başarılı giriş numaranın sayaçlarını sıfırlar.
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
import ipaddress
import logging
import time

from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.core.cache import caches
from django.core.exceptions import PermissionDenied
from django.db import transaction

from .models import telefon_duzelt

log = logging.getLogger("bostanhane.guvenlik")

NUMARA_SINIRI, NUMARA_PENCERESI = 5, 15 * 60      # numara + IP çifti
GENEL_NUMARA_SINIRI = 50                           # numara, IP'den bağımsız
IP_SINIRI, IP_PENCERESI = 20, 60
SINIR_METNI = "Çok fazla giriş denemesi yapıldı. Lütfen 15 dakika sonra tekrar deneyin."

# Caddy önde. Caddy dışarıdan gelen X-Forwarded-For'a güvenmiyor, gerçek istemci
# adresini tek değer olarak yazıyor (SUNUCU, 12.12). Konteyner Docker köprü
# ağında olduğu için REMOTE_ADDR 127.0.0.1 değil, ağ geçidi (172.x) — ilk sürüm
# yalnız 127.0.0.1'e baktığından canlıda bütün müşteriler tek IP görünüyordu.
# Kural: REMOTE_ADDR özel ağda ya da yerelse (127/8, ::1, 10/8, 172.16/12,
# 192.168/16) istek vekilden gelmiştir, başlığa bakılır. Genel adresten doğrudan
# gelen birinin uydurduğu başlık yok sayılır.
def _ozel_mi(adres):
    try:
        ip = ipaddress.ip_address(adres)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback


def _ip_sinirina_tabi(ip):
    """
    Başlıksız iç adres (vekil, konteyner ağı) IP sınırına girmez: canlıda her
    müşteri isteği Caddy'den X-Forwarded-For ile gelir; başlıksız iç adres ancak
    sunucunun içinden gelir (deneme, komut). Numara sınırları onlarda da geçerli.
    """
    return bool(ip) and not _ozel_mi(ip)


def istemci_ip(request):
    adres = (request.META.get("REMOTE_ADDR") or "") if request is not None else ""
    if _ozel_mi(adres):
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
    """Sayacı bir artırır, yeni değeri döner. Pencere ilk denemede başlar, uzamaz."""
    simdi = time.time()
    kayit = _onbellek().get(anahtar)
    if not kayit or kayit[1] <= simdi:
        kayit = (0, simdi + pencere)
    kayit = (kayit[0] + 1, kayit[1])
    _onbellek().set(anahtar, kayit, timeout=max(1, int(kayit[1] - simdi) + 1))
    return kayit[0]


def _numara(telefon):
    return telefon_duzelt(telefon) or str(telefon or "")[:40]


def _anahtarlar(request, telefon):
    """(çift, genel numara, ip ya da None) sayaç anahtarları."""
    numara, ip = _numara(telefon), istemci_ip(request)
    return (_anahtar("cift", f"{numara}|{ip}"), _anahtar("numara", numara),
            _anahtar("ip", ip) if _ip_sinirina_tabi(ip) else None)


def sinirda_mi(request, telefon):
    """Bu deneme yapılmadan durdurulmalı mı? Sayacı artırmaz (formun mesajı için)."""
    def bak():
        cift, genel, ip = _anahtarlar(request, telefon)
        return (_sayi(cift) >= NUMARA_SINIRI or _sayi(genel) >= GENEL_NUMARA_SINIRI
                or (ip is not None and _sayi(ip) >= IP_SINIRI))
    return _guvenli(bak, False)


def deneme_say(request, telefon):
    """Denemeyi sayar (şifreye bakmadan önce). Sınır aşıldıysa True."""
    def say():
        cift, genel, ip = _anahtarlar(request, telefon)
        # Sıra önemli ve engellenen istek sonraki sayaçlara dokunmaz: yoksa tek bir
        # adresten gelen, zaten engellenmiş istekler numaranın genel sayacını
        # doldurup müşteriyi her yerden kilitlerdi (güvenlik incelemesi, 12.12).
        # Böylece bir adres genel sayaca 15 dakikada en çok 5 ekleyebilir.
        if ip is not None and _artir(ip, IP_PENCERESI) > IP_SINIRI:
            return True
        if _artir(cift, NUMARA_PENCERESI) > NUMARA_SINIRI:
            return True
        if _artir(genel, NUMARA_PENCERESI) > GENEL_NUMARA_SINIRI:
            log.warning("Bir numaraya çok adresten giriş denemesi (genel sınır aşıldı)")
            return True
        return False
    return _guvenli(say, False)


def basarili_giris(request, telefon):
    def sifirla():
        cift, genel, _ip = _anahtarlar(request, telefon)
        _onbellek().delete_many([cift, genel])
    _guvenli(sifirla, None)


class SinirliGirisArkaUcu(ModelBackend):
    """ModelBackend + deneme sınırı. Sınırdaysa şifreye hiç bakılmaz."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None:
            username = kwargs.get("telefon")
        if username is None or password is None:
            return None
        if deneme_say(request, username):
            log.warning("Giriş sınırı aşıldı")
            # PermissionDenied: Django öteki arka uçlara geçmeden None döner.
            raise PermissionDenied(SINIR_METNI)
        kullanici = super().authenticate(request, username=username, password=password, **kwargs)
        if kullanici is not None:
            basarili_giris(request, username)
        return kullanici
