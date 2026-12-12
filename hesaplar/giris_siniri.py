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

# Uygulamanın girişsiz kayıt ve mahalle talebi uçları (12.12, SUNUCU onayı). Web'deki
# formlarda Turnstile var, uygulamada yok: betik sınırsız üye açıyor, kayıt cevabıyla
# numara tarıyordu. Mobil operatörler çok müşteriyi tek IP'den çıkardığı (CGNAT) için
# IP sınırları geniş; numara taramasını asıl numara sınırı keser.
KAYIT_IP_DENEME = (10, 60)               # IP başına dakikada 10 deneme
KAYIT_IP_BASARI = (10, 60 * 60)          # IP başına saatte 10 başarılı kayıt
KAYIT_NUMARA_DENEME = (5, 15 * 60)       # numara başına 15 dakikada 5 deneme
TALEP_IP = (10, 60 * 60)                 # IP başına saatte 10 mahalle talebi
GENEL_SINIR_METNI = "Çok fazla deneme yapıldı. Lütfen biraz sonra tekrar deneyin."

# Caddy önde. Caddy dışarıdan gelen X-Forwarded-For'a güvenmiyor, gerçek istemci
# adresini tek değer olarak yazıyor (SUNUCU, 12.12). Konteyner Docker köprü
# ağında olduğu için REMOTE_ADDR 127.0.0.1 değil, ağ geçidi (172.x) — ilk sürüm
# yalnız 127.0.0.1'e baktığından canlıda bütün müşteriler tek IP görünüyordu.
#
# Kural: REMOTE_ADDR vekil ağlarından biriyse istek vekilden gelmiştir, başlığa
# bakılır; genel adresten doğrudan gelen birinin uydurduğu başlık yok sayılır.
# Varsayılan ağlar geniş (özel ağlar + yerel): ağ geçidi adresi Docker ağı yeniden
# kurulunca değişebilir, dar ayar sınırı yine "herkes tek IP"ye çevirirdi. Uygulama
# portu sunucuda yalnız 127.0.0.1'e açık (SUNUCU), dışarıdan özel adresle gelinemez.
# Daraltmak için ayar: GIRIS_VEKIL_AGLARI = ["172.18.0.0/16"].
VARSAYILAN_VEKIL_AGLARI = ["127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.16.0.0/12",
                           "192.168.0.0/16", "fc00::/7"]


def _ip(adres):
    try:
        return ipaddress.ip_address((adres or "").strip())
    except ValueError:
        return None


def _vekil_mi(adres):
    ip = _ip(adres)
    if ip is None:
        return False
    aglar = getattr(settings, "GIRIS_VEKIL_AGLARI", VARSAYILAN_VEKIL_AGLARI)
    return any(ip in ipaddress.ip_network(ag) for ag in aglar)


def _istemci(request):
    """
    (adres, ip_sinirina_tabi). IP sınırından yalnız vekilden BAŞLIKSIZ gelen istek
    muaf: canlıda her müşteri isteği Caddy'den başlıkla gelir, başlıksız iç istek
    ancak sunucunun içinden gelir (deneme, komut). Başlıktaki değer özel adres
    olsa bile sınıra tabidir; IP gibi okunmuyorsa başlık yok sayılır, vekilin
    adresiyle sayılır (Caddy bozuk değer yazmaz; yazıldıysa biri oynamıştır).
    """
    adres = (request.META.get("REMOTE_ADDR") or "") if request is not None else ""
    if not _vekil_mi(adres):
        return adres, bool(adres)
    ileten = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if not ileten.strip():
        return adres, False
    # Birden çok değer gelirse en sağdaki, vekilin kendi yazdığıdır.
    son = ileten.split(",")[-1].strip()
    return (str(_ip(son)), True) if _ip(son) else (adres, True)


def istemci_ip(request):
    return _istemci(request)[0]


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
    numara, (ip, tabi) = _numara(telefon), _istemci(request)
    return (_anahtar("cift", f"{numara}|{ip}"), _anahtar("numara", numara),
            _anahtar("ip", ip) if tabi else None)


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


def _azalt(anahtar):
    """Geçici sayımı geri alır (iş başarısız oldu). Pencere değişmez."""
    kayit = _onbellek().get(anahtar)
    simdi = time.time()
    if kayit and kayit[1] > simdi and kayit[0] > 0:
        _onbellek().set(anahtar, (kayit[0] - 1, kayit[1]),
                        timeout=max(1, int(kayit[1] - simdi) + 1))


def kayit_denemesi(request, telefon):
    """
    Kayıt denemesini sayar; sınır aşıldıysa True. Engellenen istek sonraki sayaçlara
    dokunmaz. IP sınırları vekilden başlıksız gelen (sunucu içi) isteğe uygulanmaz.

    Başarılı kayıt sayacı işten ÖNCE geçici olarak artırılır (güvenlik incelemesi,
    12.12): önce bakıp sonra artırınca aynı anda gelen istekler saatlik sınırı
    aşabiliyordu. Kayıt açılmazsa `kayit_basarisiz` sayımı geri alır.
    """
    ip, tabi = _istemci(request)
    numara = telefon_duzelt(telefon) or str(telefon or "").strip()[:40]
    basari = _anahtar("kayit_basari", ip)

    def say():
        if tabi and _artir(basari, KAYIT_IP_BASARI[1]) > KAYIT_IP_BASARI[0]:
            _azalt(basari)
            return True
        if tabi and _artir(_anahtar("kayit_ip", ip), KAYIT_IP_DENEME[1]) > KAYIT_IP_DENEME[0]:
            _azalt(basari)
            return True
        if numara and _artir(_anahtar("kayit_numara", numara),
                             KAYIT_NUMARA_DENEME[1]) > KAYIT_NUMARA_DENEME[0]:
            if tabi:
                _azalt(basari)
            return True
        return False
    asildi = _guvenli(say, False)
    if asildi:
        log.warning("Kayıt sınırı aşıldı")
    return asildi


def kayit_basarisiz(request):
    """Form geçmedi, hesap açılmadı: geçici başarılı kayıt sayımı geri alınır."""
    ip, tabi = _istemci(request)
    if tabi:
        _guvenli(lambda: _azalt(_anahtar("kayit_basari", ip)), None)


def talep_denemesi(request):
    """
    Mahalle talebini işten önce sayar; sınır aşıldıysa True (aynı anda gelen istekler
    sınırı aşmasın). Talep kaydedilmezse `talep_geri_al` sayımı geri alır.
    """
    ip, tabi = _istemci(request)
    if not tabi:
        return False
    anahtar = _anahtar("talep_ip", ip)

    def say():
        if _artir(anahtar, TALEP_IP[1]) > TALEP_IP[0]:
            _azalt(anahtar)
            return True
        return False
    asildi = _guvenli(say, False)
    if asildi:
        log.warning("Mahalle talebi sınırı aşıldı")
    return asildi


def talep_geri_al(request):
    ip, tabi = _istemci(request)
    if tabi:
        _guvenli(lambda: _azalt(_anahtar("talep_ip", ip)), None)


# Girişli üyeye şifresini yeniden sorduğumuz yerler: şifre değiştir ve hesabımı sil (web ve
# uygulama). Bunlar giriş kapısından geçmez, sınırsızdı: çalınan bir oturum ya da token ile
# eski şifre tahmin edilip hesap ele geçirilebilirdi (12.12, SUNUCU onayı). Sayaç hesap
# başına, IP'den bağımsız; giriş sınırıyla aynı mantık: şifreye bakmadan ÖNCE sayılır.
SIFRE_KONTROL = (5, 15 * 60)             # hesap başına 15 dakikada 5 deneme
SIFRE_SINIR_METNI = "Çok fazla hatalı şifre denemesi yapıldı. Lütfen 15 dakika sonra tekrar deneyin."


def sifre_denemesi(kullanici):
    """Şifre denetiminden önce çağrılır; sınır aşıldıysa True (şifreye hiç bakılmaz)."""
    anahtar = _anahtar("sifre_kontrol", kullanici.pk)

    def say():
        if _artir(anahtar, SIFRE_KONTROL[1]) > SIFRE_KONTROL[0]:
            _azalt(anahtar)
            return True
        return False
    asildi = _guvenli(say, False)
    if asildi:
        log.warning("Şifre doğrulama sınırı aşıldı (kullanıcı %s)", kullanici.pk)
    return asildi


def sifre_dogru(kullanici):
    """Şifre doğru çıktı: hesabın sayacı sıfırlanır."""
    _guvenli(lambda: _onbellek().delete(_anahtar("sifre_kontrol", kullanici.pk)), None)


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
