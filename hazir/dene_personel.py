"""Panelde Personel / Üyeler ayrımı: süzme, sütunlar, yetkiler, arama kutuları."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()

from django.test.utils import setup_test_environment
setup_test_environment()
from django.test import Client

from core.models import Magaza
from hesaplar.models import Kullanici, Personel, Rol, Uye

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

c = Client(); c.login(telefon=sa.telefon, password=SIFRE)

print("— vekil modeller aynı tabloya bakıyor")
kontrol("Personel ve Kullanici aynı tablo",
        Personel._meta.db_table == Kullanici._meta.db_table)
kontrol("Uye ve Kullanici aynı tablo",
        Uye._meta.db_table == Kullanici._meta.db_table)

print("— panel ana sayfası")
y = c.get("/yonetim/")
govde = y.content.decode()
kontrol("Personel sekmesi var", "hesaplar/personel" in govde)
kontrol("Üyeler sekmesi var", "hesaplar/uye" in govde)
kontrol("eski 'Kullanıcılar' sekmesi gizlendi",
        'href="/yonetim/hesaplar/kullanici/"' not in govde)

print("— listeler süzülüyor")
y = c.get("/yonetim/hesaplar/personel/")
kontrol("personel listesi 200", y.status_code == 200, y.status_code)
beklenen = Kullanici.objects.exclude(rol=Rol.UYE).count()
kontrol(f"personel listesinde {beklenen} kayıt",
        y.context["cl"].result_count == beklenen, y.context["cl"].result_count)

y = c.get("/yonetim/hesaplar/uye/")
kontrol("üye listesi 200", y.status_code == 200, y.status_code)
beklenen = Kullanici.objects.filter(rol=Rol.UYE).count()
kontrol(f"üye listesinde {beklenen} kayıt",
        y.context["cl"].result_count == beklenen, y.context["cl"].result_count)
kontrol("üye listesinde sipariş sütunu var", "sipariş" in y.content.decode())
kontrol("üye listesinde rol sütunu YOK",
        'class="column-rol"' not in y.content.decode())

print("— üye sayıları doğru")
uye = Kullanici.objects.filter(rol=Rol.UYE).exclude(adresler=None).first()
y = c.get(f"/yonetim/hesaplar/uye/?q={uye.telefon}")
satir = y.context["cl"].result_list[0]
kontrol("adres sayısı doğru", satir._adres == uye.adresler.count(),
        f"{satir._adres} ≠ {uye.adresler.count()}")
kontrol("sipariş sayısı doğru", satir._siparis == uye.siparisler.count(),
        f"{satir._siparis} ≠ {uye.siparisler.count()}")

print("— ekleme formları")
y = c.get("/yonetim/hesaplar/uye/add/")
icerik = y.content.decode()
kontrol("üye eklemede rol kutusu yok", 'name="rol"' not in icerik)
kontrol("üye eklemede mağaza kutusu yok", 'name="magaza"' not in icerik)
y = c.post("/yonetim/hesaplar/uye/add/",
           {"telefon": "5339998877", "ad_soyad": "Deneme Üye Sekme",
            "eposta": "", "sifre1": SIFRE, "sifre2": SIFRE})
yeni = Kullanici.objects.filter(telefon="5339998877").first()
kontrol("üye eklendi ve rolü üye", yeni is not None and yeni.rol == Rol.UYE,
        yeni.rol if yeni else "açılmadı")
if yeni:
    kontrol("yeni üye Üyeler sekmesinde görünüyor",
            Uye.objects.filter(pk=yeni.pk).exists())
    kontrol("yeni üye Personel sekmesinde görünmüyor",
            not Personel.objects.filter(pk=yeni.pk).exists())
    yeni.delete()

y = c.get("/yonetim/hesaplar/personel/add/")
icerik = y.content.decode()
kontrol("personel eklemede rol kutusu var", 'name="rol"' in icerik)
kontrol("personel eklemede 'Üye' seçeneği yok", '<option value="uye">' not in icerik)

print("— arama kutuları bozulmadı (autocomplete)")
for adres in ("/yonetim/hesaplar/adres/", "/yonetim/core/ilgikaydi/"):
    y = c.get(adres)
    kontrol(f"{adres} 200", y.status_code == 200, y.status_code)
y = c.get("/yonetim/autocomplete/",
          {"app_label": "hesaplar", "model_name": "adres", "field_name": "uye",
           "term": uye.ad_soyad.split()[0]})
kontrol("üye arama kutusu cevap veriyor", y.status_code == 200, y.status_code)

print("— mağaza yöneticisi")
cy = Client(); cy.login(telefon=my.telefon, password=SIFRE)
for adres in ("/yonetim/hesaplar/personel/", "/yonetim/hesaplar/uye/"):
    y = cy.get(adres)
    kontrol(f"yönetici {adres} görüyor (403 değil)", y.status_code == 200, y.status_code)
y = cy.get("/yonetim/hesaplar/personel/")
roller = {k.rol for k in y.context["cl"].result_list}
kontrol("yönetici listesinde üye yok", Rol.UYE not in roller, roller)
magazalar = {k.magaza_id for k in y.context["cl"].result_list if k.magaza_id}
kontrol("yönetici yalnızca kendi mağazasının personelini görüyor",
        magazalar <= {m.pk}, magazalar)
y = cy.get("/yonetim/hesaplar/personel/add/")
kontrol("yönetici süper admin rolü seçemiyor",
        '<option value="super_admin">' not in y.content.decode())

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} hata")
