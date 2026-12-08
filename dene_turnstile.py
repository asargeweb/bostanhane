"""Robot koruması (Cloudflare Turnstile, ORTAK-ALTYAPI 09.12 İş 4). Ağa çıkmaz: Cloudflare cevabı taklit edilir."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()
from django.test.utils import setup_test_environment
setup_test_environment()

from unittest import mock

import requests
from django.test import Client, override_settings

from hesaplar.models import Kullanici

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

ANAHTARLAR = dict(TURNSTILE_SITE_KEY="1x00000000000000000000AA", TURNSTILE_SECRET_KEY="sahte-gizli",
                  ALLOWED_HOSTS=["localhost"])
TEL = "5559000001"
SIFRE = "Deneme-sifre-2026"
Kullanici.objects.filter(telefon=TEL).delete()
uye = Kullanici.objects.create_user(telefon=TEL, password=SIFRE, ad_soyad="Turnstile Deneme")

def cevap(basari=True, kodlar=()):
    m = mock.Mock(status_code=200)
    m.raise_for_status = mock.Mock()
    m.json = mock.Mock(return_value={"success": basari, "error-codes": list(kodlar)})
    return m

def giris(c, jeton=None):
    veri = {"telefon": TEL, "sifre": SIFRE}
    if jeton is not None:
        veri["cf-turnstile-response"] = jeton
    return c.post("/giris/", veri)

print("— kapalıyken")
with override_settings(TURNSTILE_SITE_KEY="", TURNSTILE_SECRET_KEY="", ALLOWED_HOSTS=["localhost"]):
    c = Client(HTTP_HOST="localhost")
    for yol in ["/giris/", "/kayit/", "/mahalleme-gelin/"]:
        m = c.get(yol).content.decode()
        kontrol(f"{yol} kutu ve Cloudflare betiği yok", "cf-turnstile" not in m and "challenges.cloudflare" not in m)
    with mock.patch("requests.post") as cagri:
        r = giris(c)
        kontrol("jetonsuz giriş olur, Cloudflare'e sorulmaz", r.status_code == 302 and not cagri.called, r.status_code)
    kontrol("gizlilikte robot bölümü yok", "Robot koruması" not in Client(HTTP_HOST="localhost").get("/gizlilik/").content.decode())

print("— açıkken")
with override_settings(**ANAHTARLAR):
    for yol in ["/giris/", "/kayit/", "/mahalleme-gelin/"]:
        m = Client(HTTP_HOST="localhost").get(yol).content.decode()
        kontrol(f"{yol} kutu var", 'class="cf-turnstile"' in m and ANAHTARLAR["TURNSTILE_SITE_KEY"] in m)
        kontrol(f"{yol} gizli anahtar sayfada yok", "sahte-gizli" not in m)
    g = Client(HTTP_HOST="localhost").get("/gizlilik/").content.decode()
    kontrol("gizlilikte robot bölümü var", "Robot koruması" in g and "Cloudflare" in g)

    c = Client(HTTP_HOST="localhost")
    with mock.patch("requests.post") as cagri, mock.patch("django.contrib.auth.authenticate") as yetki:
        r = giris(c)
        kontrol("jetonsuz giriş durur, Cloudflare'e sorulmaz", r.status_code == 200 and not cagri.called
                and "_auth_user_id" not in c.session, r.status_code)
        kontrol("hata metni gösterilir", "Robot denetimi" in r.content.decode())
        kontrol("şifre geri basılmaz", SIFRE not in r.content.decode())
    with mock.patch("requests.post", return_value=cevap(False, ["invalid-input-response"])):
        r = giris(c, "kotu-jeton")
        kontrol("Cloudflare reddedince giriş yok", "_auth_user_id" not in c.session and "Robot denetimi" in r.content.decode())
    with mock.patch("hesaplar.forms.authenticate") as yetki, \
         mock.patch("requests.post", return_value=cevap(False)):
        giris(c, "kotu-jeton")
        kontrol("reddedilen girişte şifre hiç denenmez", not yetki.called)
    with mock.patch("requests.post", return_value=cevap(True)) as cagri:
        r = giris(c, "iyi-jeton")
        gonderilen = cagri.call_args.kwargs.get("data", {})
        kontrol("Cloudflare onaylayınca giriş olur", r.status_code == 302 and "_auth_user_id" in c.session, r.status_code)
        kontrol("Cloudflare'e yalnız gizli anahtar ve jeton gider (IP ve telefon yok)",
                set(gonderilen) == {"secret", "response"}, gonderilen)
    c = Client(HTTP_HOST="localhost")
    with mock.patch("requests.post", side_effect=requests.ConnectionError("kapali")):
        r = giris(c, "herhangi")
        kontrol("Cloudflare'e ulaşılamazsa engellenmez", r.status_code == 302 and "_auth_user_id" in c.session, r.status_code)
    c = Client(HTTP_HOST="localhost")
    with mock.patch("requests.post", side_effect=requests.Timeout()):
        r = giris(c, "herhangi")
        kontrol("zaman aşımında da engellenmez", r.status_code == 302, r.status_code)

    once = Kullanici.objects.count()
    with mock.patch("requests.post", return_value=cevap(False)):
        r = Client(HTTP_HOST="localhost").post("/kayit/", {
            "ad_soyad": "Robot", "telefon": "5559000002", "sifre1": SIFRE, "sifre2": SIFRE,
            "cf-turnstile-response": "kotu"})
        kontrol("reddedilen kayıtta hesap açılmaz", Kullanici.objects.count() == once and "Robot denetimi" in r.content.decode())
        kontrol("reddedilen kayıtta ad geri basılır, şifre basılmaz",
                "Robot" in r.content.decode() and SIFRE not in r.content.decode())
    from core.models import IlgiKaydi
    once = IlgiKaydi.objects.count()
    with mock.patch("requests.post", return_value=cevap(False)):
        r = Client(HTTP_HOST="localhost").post("/mahalleme-gelin/", {"ad_soyad": "Robot", "telefon": "5559000003",
                                                                    "cf-turnstile-response": "kotu"})
        kontrol("reddedilen mahalle talebinde kayıt açılmaz",
                IlgiKaydi.objects.count() == once and "Robot denetimi" in r.content.decode(), r.status_code)

uye.delete()
print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} HATA")
