"""Hata takibi (GlitchTip/Sentry, ORTAK-ALTYAPI 09.12 İş 6). Ağa çıkmaz: olaylar sahte taşıyıcıda yakalanır."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()
from django.test.utils import setup_test_environment
setup_test_environment()

import json

from django.conf import settings

from core import hata_takibi as ht

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

print("— kapalıyken")
kontrol("SENTRY_DSN boşsa kurulmaz", ht.kur("") is False)
kontrol("ayarda kapalı (DSN tanımsız)", settings.HATA_TAKIBI_ACIK is (bool(settings.SENTRY_DSN)))

print("— maskeleme")
ornek = ("Üye 5321112233 / 0532 111 22 33 / +90 532 111 2233, TC 12345678950, "
         "e-posta ali.veli@ornek.com.tr, IBAN TR33 0006 1005 1978 6457 8413 26, sipariş BH-2026-000597, tutar 737,05")
m = ht.maskele(ornek)
kontrol("telefonlar maskelendi", "5321112233" not in m and "111 22 33" not in m and "2233" not in m, m)
kontrol("TC maskelendi", "12345678950" not in m, m)
kontrol("e-posta maskelendi", "ali.veli" not in m, m)
kontrol("IBAN maskelendi", "TR33" not in m and "8413" not in m, m)
kontrol("sipariş numarası ve tutar kalır", "BH-2026-000597" in m and "737,05" in m, m)

olay = {
    "request": {"method": "POST", "url": "https://www.bostanhane.com/sepet/?telefon=5321112233",
                "data": {"sifre": "x", "adres": "Müftü"}, "cookies": {"sessionid": "abc"},
                "headers": {"Cookie": "sessionid=abc", "Authorization": "Token z"},
                "query_string": "telefon=5321112233", "env": {"REMOTE_ADDR": "1.2.3.4"}},
    "user": {"id": 5, "ip_address": "1.2.3.4"},
    "exception": {"values": [{"type": "ValueError", "value": "numara 5321112233 bozuk",
                              "stacktrace": {"frames": [{"function": "f", "vars": {"adres": "Müftü"}}]}}]},
    "breadcrumbs": {"values": [{"message": "SELECT ... WHERE telefon = '5321112233'"}]},
    "extra": {"eposta": "a@b.co"},
}
t = ht.olayi_temizle(olay)
metin = json.dumps(t, ensure_ascii=False)
kontrol("istek gövdesi, çerez, başlık, sorgu, ortam silindi",
        set(t["request"]) == {"method", "url"} and "?" not in t["request"]["url"], t["request"])
kontrol("kullanıcı bilgisi silindi", "user" not in t)
kontrol("yerel değişkenler silindi", "Müftü" not in metin, metin)
kontrol("olaydaki hiçbir yerde telefon/e-posta kalmadı",
        "5321112233" not in metin and "a@b.co" not in metin, metin)

print("— gerçek SDK'dan geçen olay (ağa çıkmadan)")
import sentry_sdk
from sentry_sdk.transport import Transport

yakalanan = []
class SahteTasiyici(Transport):
    def capture_envelope(self, zarf):
        for parca in zarf.items:
            if parca.headers.get("type") == "event":
                yakalanan.append(parca.payload.json)

sentry_sdk.init(dsn="https://anahtar@glitchtip.example/1", transport=SahteTasiyici,
                send_default_pii=False, include_local_variables=False, traces_sample_rate=0,
                before_send=ht.olayi_temizle, before_breadcrumb=ht.iz_temizle)
def patlayan(telefon="5321112233", adres="Müftü Mah."):
    raise RuntimeError(f"bozuk numara {telefon}")
try:
    patlayan()
except RuntimeError:
    sentry_sdk.capture_exception()
sentry_sdk.flush(2)
kontrol("olay yakalandı", len(yakalanan) == 1, len(yakalanan))
giden = json.dumps(yakalanan, ensure_ascii=False)
kontrol("dışarı giden olayda telefon ve adres yok",
        "5321112233" not in giden and "Müftü" not in giden, giden[:400])
kontrol("hata türü ve yeri duruyor", "RuntimeError" in giden and "patlayan" in giden)
sentry_sdk.init(dsn="")   # kapat

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} HATA")
