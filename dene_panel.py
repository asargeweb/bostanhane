"""Panel sadeleştirmesi (talimat 05.12 C): bölüm adları, menü sırası, gizlenen satırlar, yetki kırılmadı mı.
YEREL veritabanında çalıştır, canlıda değil."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()

from django.test.utils import setup_test_environment
setup_test_environment()
from io import StringIO

from django.core.management import call_command
from django.test import Client

from core.models import Magaza
from hesaplar.models import Kullanici, Rol

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

SIFRE = "DenemeSifre!2026"
m = Magaza.objects.get(slug="beysehir")
sa = Kullanici.objects.filter(rol=Rol.SUPER_ADMIN).first()
sa.set_password(SIFRE); sa.save()
my = Kullanici.objects.filter(rol=Rol.MAGAZA_YONETICISI, magaza=m).first()
my.set_password(SIFRE); my.save()

c_sa = Client(); c_sa.login(telefon=sa.telefon, password=SIFRE)
c_my = Client(); c_my.login(telefon=my.telefon, password=SIFRE)

BEKLENEN = ["Siparişler", "Mağaza ve teslimat", "Katalog", "Müşteri bildirimleri",
            "Ödeme", "Giden mesajlar", "Kişiler"]


def menu(istemci):
    y = istemci.get("/yonetim/")
    return y, y.context["app_list"]


def satirlar(app_list):
    return {(b["app_label"], md["object_name"]) for b in app_list for md in b["models"]}


print("— süper admin: yedi bölüm, yeni adlar, işe göre sıra")
y, liste = menu(c_sa)
kontrol("panel ana sayfası 200", y.status_code == 200, y.status_code)
adlar = [b["name"] for b in liste]
kontrol("yedi bölüm, belirtilen sırada", adlar == BEKLENEN, adlar)
for eski in ["Çekirdek", "Talepler", "Bildirimler", "Hesaplar"]:
    kontrol(f"eski ad '{eski}' yok", eski not in adlar)
s = satirlar(liste)
kontrol("Gruplar menüde yok", ("auth", "Group") not in s)
kontrol("Sepetler menüde yok", ("siparis", "Sepet") not in s)
kontrol("Simgeler (uygulama girişi) menüde yok", ("authtoken", "TokenProxy") not in s)
kontrol("süper adminde İller / İlçeler / Mahalleler var",
        {("core", "Il"), ("core", "Ilce"), ("core", "Mahalle")} <= s)
kontrol("süper adminde Birimler var", ("katalog", "Birim") in s)
ilgi = next((md for b in liste for md in b["models"] if md["object_name"] == "IlgiKaydi"), None)
kontrol("'Mahalle talepleri' adıyla görünüyor", ilgi and ilgi["name"] == "Mahalle talepleri",
        ilgi and ilgi["name"])

print("— mağaza yöneticisi: sade menü")
y, liste = menu(c_my)
s = satirlar(liste)
for satir in [("core", "Il"), ("core", "Ilce"), ("core", "Mahalle"), ("katalog", "Birim"),
              ("auth", "Group"), ("siparis", "Sepet")]:
    kontrol(f"{satir[1]} menüde yok", satir not in s)
adlar = [b["name"] for b in liste]
kontrol("bölümler yine işe göre sırada (görünenler)",
        adlar == [a for a in BEKLENEN if a in adlar], adlar)

print("— sadeleştirme yetki kırmadı (403 yok)")
for adres in ["/yonetim/siparis/siparis/", "/yonetim/siparis/siparis/?teslim=bugun",
              "/yonetim/siparis/siparis/?teslim=yarin", "/yonetim/siparis/siparis/?teslim=hafta",
              "/yonetim/katalog/urun/", "/yonetim/katalog/magazaurun/",
              "/yonetim/talep/talep/", "/yonetim/bildirim/bildirim/",
              "/yonetim/hesaplar/adres/", "/yonetim/core/hizmetmahallesi/add/"]:
    r = c_my.get(adres)
    kontrol(f"yönetici {adres} 200", r.status_code == 200, r.status_code)

print("— gizlenen satırlar kayıtlı: adres çalışıyor, arama kutuları bozulmadı (E039)")
for adres in ["/yonetim/auth/group/", "/yonetim/siparis/sepet/", "/yonetim/core/mahalle/",
              "/yonetim/katalog/birim/", "/yonetim/core/ilgikaydi/", "/yonetim/hesaplar/adres/add/",
              "/yonetim/authtoken/tokenproxy/"]:
    r = c_sa.get(adres)
    kontrol(f"süper admin {adres} 200", r.status_code == 200, r.status_code)
r = c_my.get("/yonetim/autocomplete/", {"app_label": "core", "model_name": "hizmetmahallesi",
                                        "field_name": "mahalle", "term": "Müf"})
kontrol("yöneticide mahalle arama kutusu çalışıyor", r.status_code == 200
        and any("Müftü" in x["text"] for x in r.json()["results"]), r.status_code)
cikti = StringIO()
call_command("check", stdout=cikti)
kontrol("manage.py check temiz (E039 yok)", "no issues" in cikti.getvalue(), cikti.getvalue())

print("— sipariş listesi")
r = c_sa.get("/yonetim/siparis/siparis/")
govde = r.content.decode()
kontrol("mühür sütunu var", "column-muhur" in govde)
kontrol("tarih şeridi teslim gününe göre",
        r.context["cl"].date_hierarchy == "teslim_takvimi__tarih", r.context["cl"].date_hierarchy)
kontrol("'teslim günü' süzgeci var", "teslim günü" in govde)

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} HATA")
