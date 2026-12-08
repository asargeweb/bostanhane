"""Ziyaretçi sayımı (Umami, ORTAK-ALTYAPI 09.12 İş 5): kapalıyken iz yok, açıkken yalnız herkese açık sayfalarda."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()
from django.test.utils import setup_test_environment
setup_test_environment()

from django.test import Client, override_settings

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

ADRES = "https://istatistik.example.com"
KIMLIK = "00000000-0000-4000-8000-000000000000"
c = Client(HTTP_HOST="localhost")

print("— kapalıyken")
with override_settings(UMAMI_URL="", UMAMI_SITE_ID="", ALLOWED_HOSTS=["localhost"]):
    for yol in ["/", "/gizlilik/"]:
        r = c.get(yol)
        kontrol(f"{yol} betik yok", "data-website-id" not in r.content.decode(), r.status_code)
    kontrol("gizlilikte sayım bölümü yok", "Ziyaretçi sayımı" not in c.get("/gizlilik/").content.decode())

print("— açıkken")
with override_settings(UMAMI_URL=ADRES, UMAMI_SITE_ID=KIMLIK, ALLOWED_HOSTS=["localhost"]):
    r = c.get("/")
    m = r.content.decode()
    kontrol("ana sayfada betik var", f'{ADRES}/script.js' in m and KIMLIK in m, r.status_code)
    kontrol("sorgu dizesi ve # gönderilmez, izleme istemeyene saygı",
            'data-exclude-search="true"' in m and 'data-exclude-hash="true"' in m and 'data-do-not-track="true"' in m)
    g = c.get("/gizlilik/").content.decode()
    kontrol("gizlilikte betik ve sayım bölümü var", KIMLIK in g and "Ziyaretçi sayımı" in g and "çerez" in g)
    from core.templatetags.istatistik import SAYILMAYAN_YOLLAR
    kontrol("hesap/panel/depo/kurye/sepet sayılmaz",
            all(y in SAYILMAYAN_YOLLAR for y in ["/hesabim/", "/panel/", "/depo/", "/kurye/", "/sepet/", "/yonetim/"]))
    from django.template import Context, Template
    from django.test import RequestFactory
    sablon = Template("{% load istatistik %}{% umami_betigi %}")
    for yol in ["/hesabim/", "/panel/siparisler/", "/kurye/", "/depo/"]:
        cikti = sablon.render(Context({"request": RequestFactory().get(yol)}))
        kontrol(f"{yol} betik yok", cikti.strip() == "", cikti)

with override_settings(UMAMI_URL="http://istatistik.example.com", UMAMI_SITE_ID=KIMLIK, ALLOWED_HOSTS=["localhost"]):
    kontrol("https olmayan adres kabul edilmez", "data-website-id" not in c.get("/").content.decode())

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} HATA")
