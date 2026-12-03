"""Talep: açma kuralları, süre, karar + gerçek iade, iade başarısızsa talep açık kalır, panel."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()

from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.test import override_settings
from django.test.utils import setup_test_environment
from django.utils import timezone
setup_test_environment()
from django.test import Client

from core.models import Magaza, SatisAyarlari, TeslimTakvimi
from katalog.models import MagazaUrun, StokHareketi
from hesaplar.models import Kullanici, Rol
from siparis.models import Sepet, Siparis
from odeme.islemler import provizyon_al, cekim_yap
from odeme.models import OdemeIslemi
from talep.models import Talep, gorsel_yuklenebilir_mi
from talep.islemler import talep_ac, karara_bagla, acik_talebi_var_mi

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

SIFRE = "DenemeSifre!2026"
m = Magaza.objects.get(slug="beysehir")
ayarlar = SatisAyarlari.getir(m)
uye = Kullanici.objects.filter(rol=Rol.UYE).exclude(adresler=None).first()
# Yerelde kesim servisi çalışmadığı için kesim saati geçmiş ama hâlâ "açık"
# günler kalabiliyor; onlardan birini seçince betik "sipariş saati doldu" diye
# çöküyor (kodda sorun olmadığı hâlde). Önce kesimi ileride olan açık bir gün
# arıyoruz; öyle bir gün hiç yoksa en son günün kesimini ileriye alıyoruz.
# Böylece betik kimin veritabanında çalışırsa çalışsın geçiyor.
takvim = (TeslimTakvimi.objects
          .filter(hizmet_mahallesi__magaza=m, durum=TeslimTakvimi.Durum.ACIK,
                  kesim_zamani__gt=timezone.now())
          .order_by("tarih").first())
if takvim is None:
    takvim = (TeslimTakvimi.objects.filter(hizmet_mahallesi__magaza=m)
              .order_by("-tarih").first())
    takvim.durum = TeslimTakvimi.Durum.ACIK
    takvim.kesim_zamani = timezone.now() + timedelta(hours=6)
    takvim.save(update_fields=["durum", "kesim_zamani", "guncellendi"])
yon = Kullanici.objects.filter(rol=Rol.MAGAZA_YONETICISI, magaza=m).first()
yon.set_password(SIFRE); yon.save()

dom = MagazaUrun.objects.get(magaza=m, urun__slug="domates"); dom.fiyat=Decimal("32.90"); dom.aktif=True; dom.save()
bal = MagazaUrun.objects.get(magaza=m, urun__slug="suzme-cicek-bali-850-g"); bal.fiyat=Decimal("320.00"); bal.aktif=True; bal.save()
if (bal.stok or 0) < 10: bal.stok_degistir(10-(bal.stok or 0), StokHareketi.Tur.MAL_KABUL, aciklama="talep denemesi")

def teslim_edilmis_siparis():
    takvim.durum = TeslimTakvimi.Durum.ACIK; takvim.save(update_fields=["durum","guncellendi"])
    s,_ = Sepet.objects.get_or_create(uye=uye, magaza=m); s.kalemler.all().delete()
    s.teslim_takvimi=takvim; s.adres=uye.varsayilan_adres; s.save()
    s.ekle(dom,"1.5"); s.ekle(bal,2)
    sip = s.siparise_cevir(kullanici=uye)
    provizyon_al(sip, kullanici=uye)
    sip.refresh_from_db()
    for k in sip.kalemler.all():
        k.tartim_gir(k.siparis_miktari, kullanici=uye)
    sip.refresh_from_db()
    cekim_yap(sip, kullanici=uye)
    sip.refresh_from_db()
    sip.durum = Siparis.Durum.TESLIM_EDILDI
    sip.teslim_zamani = timezone.now()
    sip.save(update_fields=["durum", "teslim_zamani", "guncellendi"])
    return sip

print("— talep açma kuralları")
sip = teslim_edilmis_siparis()
kalem = sip.kalemler.filter(urun_adi__icontains="Domates").first()
print(f"       {sip.numara} · çekilen {sip.cekilen_tutar} · domates kalemi {kalem.tutar}")

t = talep_ac(sip, uye, Talep.Tur.KUSURLU, "Domatesler ezik geldi", kalem=kalem)
kontrol("talep açıldı", t.pk is not None)
kontrol("durum açık", t.durum == Talep.Durum.ACIK)
kontrol("en fazla iade = kalem tutarı", t.en_fazla_iade == kalem.tutar, t.en_fazla_iade)

ayni = talep_ac(sip, uye, Talep.Tur.KUSURLU, "yine ezik", kalem=kalem)
kontrol("aynı kalem için ikinci talep açılmadı", ayni.pk == t.pk)

print("— teslim edilmemiş siparişe talep açılmıyor")
sip2 = teslim_edilmis_siparis()
sip2.durum = Siparis.Durum.YOLDA; sip2.save(update_fields=["durum","guncellendi"])
try:
    talep_ac(sip2, uye, Talep.Tur.KUSURLU, "deneme")
    kontrol("teslim edilmemişte reddedilmeli", False)
except ValidationError as e:
    kontrol("teslim edilmemişte reddedildi", "teslim edilmedi" in " ".join(e.messages))

print("— süre dolunca talep açılmıyor")
sip2.durum = Siparis.Durum.TESLIM_EDILDI
sip2.teslim_zamani = timezone.now() - timezone.timedelta(hours=ayarlar.talep_acma_suresi_saat + 1)
sip2.save(update_fields=["durum","teslim_zamani","guncellendi"])
try:
    talep_ac(sip2, uye, Talep.Tur.KUSURLU, "geç kaldım")
    kontrol("süre dolunca reddedilmeli", False)
except ValidationError as e:
    kontrol("süre dolunca reddedildi", "süresi doldu" in " ".join(e.messages))

print("— otomatik onay açık talebi olan siparişe dokunmaz")
kontrol("açık talebi var", acik_talebi_var_mi(sip))
kontrol("diğer siparişte açık talep yok", not acik_talebi_var_mi(sip2))

print("— karar: kalem tutarından fazla iade reddediliyor")
try:
    karara_bagla(t, Talep.Durum.KABUL, yon, "Haklısınız", iade_tutari=kalem.tutar + Decimal("50"))
    kontrol("fazla iade reddedilmeli", False)
except ValidationError as e:
    kontrol("fazla iade reddedildi", "En fazla" in " ".join(e.messages))

print("— karar: açıklama zorunlu")
try:
    karara_bagla(t, Talep.Durum.KABUL, yon, "   ", iade_tutari=Decimal("10"))
    kontrol("açıklamasız karar reddedilmeli", False)
except ValidationError as e:
    kontrol("açıklamasız karar reddedildi", "açıklama" in " ".join(e.messages).lower())

print("— iade başarısızsa talep AÇIK kalmalı")
onceki_iade = sip.odeme_islemleri.filter(tur=OdemeIslemi.Tur.IADE).count()
with override_settings(DENEME_ODEME_HATASI="99|Sağlayıcı reddetti"):
    try:
        karara_bagla(t, Talep.Durum.KABUL, yon, "Ezik ürün, iade ediyoruz",
                     iade_tutari=kalem.tutar)
        kontrol("iade başarısızken karar reddedilmeli", False)
    except ValidationError as e:
        kontrol("iade başarısızken karar reddedildi", "İade yapılamadı" in " ".join(e.messages))
t.refresh_from_db()
kontrol("talep hâlâ açık", t.durum == Talep.Durum.ACIK, t.durum)
kontrol("iade tutarı yazılmadı", t.iade_tutari == Decimal("0.00"), t.iade_tutari)

print("— karar: kabul, para gerçekten iade ediliyor")
onceki_cekilen = sip.cekilen_tutar
t2 = karara_bagla(t, Talep.Durum.KABUL, yon, "Ezik ürün, bedelini iade ettik",
                  iade_tutari=kalem.tutar)
sip.refresh_from_db()
kontrol("talep kabul edildi", t2.durum == Talep.Durum.KABUL)
kontrol("iade tutarı kaydedildi", t2.iade_tutari == kalem.tutar, t2.iade_tutari)
kontrol("kararı veren yazıldı", t2.karar_veren_id == yon.pk)
kontrol("ödeme defterine iade yazıldı",
        sip.odeme_islemleri.filter(tur=OdemeIslemi.Tur.IADE,
                                   durum=OdemeIslemi.Durum.BASARILI).count() == onceki_iade + 1)
kontrol("siparişte çekilen tutar düştü",
        sip.cekilen_tutar == onceki_cekilen - kalem.tutar, sip.cekilen_tutar)
kontrol("ödeme durumu kısmi iade",
        sip.odeme_durumu == Siparis.OdemeDurumu.KISMI_IADE, sip.odeme_durumu)
kontrol("artık açık talep yok", not acik_talebi_var_mi(sip))

print("— karara bağlanmış talep ikinci kez karara bağlanamaz")
try:
    karara_bagla(t2, Talep.Durum.RED, yon, "fikir değiştirdim")
    kontrol("ikinci karar reddedilmeli", False)
except ValidationError as e:
    kontrol("ikinci karar reddedildi", "zaten karara" in " ".join(e.messages))

print("— fotoğraf yükleme kilidi")
kontrol("yerelde (DEBUG) fotoğraf yüklenebilir", gorsel_yuklenebilir_mi())
with override_settings(DEBUG=False):
    kontrol("canlıda depolama yokken fotoğraf KAPALI", not gorsel_yuklenebilir_mi())
    with override_settings(STORAGES={"default": {"BACKEND": "storages.backends.s3.S3Storage"},
                                     "staticfiles": {"BACKEND": "x"}}):
        kontrol("canlıda depolama varken fotoğraf açık", gorsel_yuklenebilir_mi())

print("— panel")
c = Client(); c.login(telefon=yon.telefon, password=SIFRE)
y = c.get("/yonetim/talep/talep/")
kontrol("talep listesi 200", y.status_code == 200, y.status_code)
y = c.get(f"/yonetim/talep/talep/{t2.pk}/change/")
kontrol("talep sayfası 200", y.status_code == 200, y.status_code)
icerik = y.content.decode() if y.status_code == 200 else ""
kontrol("en fazla iade özette yazıyor", "en fazla" in icerik.lower())
kontrol("karar kutusu var", 'name="karar"' in icerik)
kontrol("durum doğrudan düzenlenemiyor", 'name="durum"' not in icerik)
y = c.get("/yonetim/talep/talep/add/")
kontrol("talep ekleme kapalı", y.status_code in (302, 403), y.status_code)
y = c.get(f"/yonetim/talep/talep/{t2.pk}/delete/")
kontrol("talep silme kapalı", y.status_code in (302, 403), y.status_code)

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} hata")
