"""
Testi olmayan web akışları (kalite turu 11.12): sipariş sayfalarında sahiplik,
teslim onayı ve sorun bildirimi web'den, sepet kalemi, depo yetkisi, adres
yardımcı uçları, yasal metinler.
"""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()
from django.test.utils import setup_test_environment
setup_test_environment()

import re
from datetime import timedelta
from decimal import Decimal

from django.test import Client, override_settings
from django.utils import timezone

from core.models import Magaza, Mahalle, TeslimTakvimi
from hesaplar.models import Kullanici, Rol
from katalog.models import MagazaUrun, StokHareketi
from odeme.islemler import cekim_yap, provizyon_al
from siparis.models import Sepet, Siparis
from talep.models import Talep

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

H = dict(HTTP_HOST="localhost")
m = Magaza.objects.get(slug="beysehir")
uyeler = list(Kullanici.objects.filter(rol=Rol.UYE, is_active=True).exclude(adresler=None).order_by("pk")[:2])
uye = uyeler[0]
diger = Kullanici.objects.filter(rol=Rol.UYE, is_active=True).exclude(pk=uye.pk).first()
paketleme = Kullanici.objects.filter(rol=Rol.PAKETLEME, magaza=m, is_active=True).first()
kurye = Kullanici.objects.filter(rol=Rol.KURYE, magaza=m, is_active=True).first()

takvim = (TeslimTakvimi.objects.filter(hizmet_mahallesi__magaza=m, durum=TeslimTakvimi.Durum.ACIK,
                                       kesim_zamani__gt=timezone.now()).order_by("tarih").first())
if takvim is None:   # yerelde kesim servisi yok: en son günün kesimini ileri al (dene_talep ile aynı)
    takvim = TeslimTakvimi.objects.filter(hizmet_mahallesi__magaza=m).order_by("-tarih").first()
    takvim.durum = TeslimTakvimi.Durum.ACIK
    takvim.kesim_zamani = timezone.now() + timedelta(hours=6)
    takvim.save(update_fields=["durum", "kesim_zamani", "guncellendi"])

bal = MagazaUrun.objects.get(magaza=m, urun__slug="suzme-cicek-bali-850-g")
bal.fiyat = Decimal("320.00"); bal.aktif = True; bal.save()
if (bal.stok or 0) < 10:
    bal.stok_degistir(10 - (bal.stok or 0), StokHareketi.Tur.MAL_KABUL, aciklama="web akış denemesi")


def teslim_edilmis_siparis():
    takvim.durum = TeslimTakvimi.Durum.ACIK; takvim.save(update_fields=["durum", "guncellendi"])
    s, _ = Sepet.objects.get_or_create(uye=uye, magaza=m); s.kalemler.all().delete()
    s.teslim_takvimi = takvim; s.adres = uye.varsayilan_adres; s.save()
    s.ekle(bal, 2)
    sip = s.siparise_cevir(kullanici=uye)
    provizyon_al(sip, kullanici=uye); sip.refresh_from_db()
    for k in sip.kalemler.all():
        k.tartim_gir(k.siparis_miktari, kullanici=uye)
    sip.refresh_from_db(); cekim_yap(sip, kullanici=uye); sip.refresh_from_db()
    sip.durum = Siparis.Durum.TESLIM_EDILDI; sip.teslim_zamani = timezone.now()
    sip.save(update_fields=["durum", "teslim_zamani", "guncellendi"])
    return sip


with override_settings(ALLOWED_HOSTS=["localhost"]):
    sahip = Client(); sahip.force_login(uye)
    yabanci = Client(); yabanci.force_login(diger)
    misafir = Client()

    print("— sipariş sayfaları: yalnız sahibi görür")
    sip = teslim_edilmis_siparis()
    for ad, yol in [("detay", f"/hesabim/siparisler/{sip.numara}/"),
                    ("sözleşme", f"/hesabim/siparisler/{sip.numara}/sozlesme/")]:
        r = sahip.get(yol, **H)
        kontrol(f"{ad}: sahibi açar", r.status_code == 200 and sip.numara in r.content.decode(), r.status_code)
        kontrol(f"{ad}: başka üye 404 (başkasının siparişi görünmez)", yabanci.get(yol, **H).status_code == 404)
        r = misafir.get(yol, **H)
        kontrol(f"{ad}: girişsiz ziyaretçi girişe yönlenir", r.status_code == 302 and "/giris/" in r["Location"], r.status_code)
    r = sahip.get("/hesabim/siparisler/", **H)
    kontrol("siparişlerim listesinde sipariş var", r.status_code == 200 and sip.numara in r.content.decode())
    kontrol("başka üyenin listesinde bu sipariş yok", sip.numara not in yabanci.get("/hesabim/siparisler/", **H).content.decode())

    print("— teslim onayı (web)")
    yol = f"/hesabim/siparisler/{sip.numara}/teslim-onayi/"
    kontrol("GET kabul edilmez", sahip.get(yol, **H).status_code == 405)
    r = yabanci.post(yol, **H)
    sip.refresh_from_db()
    kontrol("başka üye onaylayamaz (404, onay boş)", r.status_code == 404 and sip.onay_zamani is None, r.status_code)
    r = sahip.post(yol, **H)
    sip.refresh_from_db()
    kontrol("sahibi onaylar", r.status_code == 302 and sip.onay_zamani is not None, r.status_code)
    once = sip.onay_zamani
    r = sahip.post(yol, follow=True, **H)
    sip.refresh_from_db()
    kontrol("ikinci onay reddedilir, zaman değişmez", sip.onay_zamani == once and "verilemez" in r.content.decode())

    print("— sorun bildirimi (web)")
    sip2 = teslim_edilmis_siparis()
    yol = f"/hesabim/siparisler/{sip2.numara}/sorun/"
    veri = {"tur": Talep.Tur.KUSURLU, "aciklama": "Kavanozun kapağı kırık geldi.", "kalem": ""}
    r = yabanci.post(yol, veri, **H)
    kontrol("başka üye bildirim açamaz (404)", r.status_code == 404 and not Talep.objects.filter(siparis=sip2).exists(), r.status_code)
    r = sahip.post(yol, {"tur": Talep.Tur.KUSURLU, "aciklama": ""}, **H)
    kontrol("açıklamasız bildirim 400, kayıt yok", r.status_code == 400 and not Talep.objects.filter(siparis=sip2).exists(), r.status_code)
    r = sahip.post(yol, veri, **H)
    kontrol("sahibi bildirim açar", r.status_code == 302 and Talep.objects.filter(siparis=sip2).count() == 1, r.status_code)
    kontrol("açık bildirim varken teslim onayı istenmez",
            "teslim-onayi" not in sahip.get(f"/hesabim/siparisler/{sip2.numara}/", **H).content.decode())

    print("— sepet kalemi: başkasının sepetine dokunulamaz")
    s, _ = Sepet.objects.get_or_create(uye=uye, magaza=m); s.kalemler.all().delete()
    s.teslim_takvimi = takvim; s.adres = uye.varsayilan_adres; s.save()
    kalem = s.ekle(bal, 1) or s.kalemler.first()
    kalem = s.kalemler.first()
    r = yabanci.post(f"/sepet/kalem/{kalem.pk}/", {"miktar": "5"}, **H)
    kalem.refresh_from_db()
    kontrol("başka üye miktar değiştiremez", kalem.miktar == 1 and r.status_code in (302, 404), (r.status_code, kalem.miktar))
    r = sahip.post(f"/sepet/kalem/{kalem.pk}/", {"miktar": "3"}, **H)
    kalem.refresh_from_db()
    kontrol("sahibi miktarı değiştirir", kalem.miktar == 3, kalem.miktar)
    sahip.post(f"/sepet/kalem/{kalem.pk}/", {"sil": "1"}, **H)
    kontrol("sahibi kalemi siler", not s.kalemler.filter(pk=kalem.pk).exists())

    print("— depo ekranları yalnız personele")
    gun_yolu = f"/depo/gun/{takvim.pk}/"
    if paketleme:
        p = Client(); p.force_login(paketleme)
        kontrol("paketleme günü açar", p.get(gun_yolu, **H).status_code == 200)
        kontrol("paketleme alım listesine takvimden gider", p.get(f"/depo/alim/takvim/{takvim.pk}/", **H).status_code == 302)
    for ad, istemci in [("üye", sahip), ("girişsiz", misafir)] + ([("kurye", Client())] if kurye else []):
        if ad == "kurye": istemci.force_login(kurye)
        r = istemci.get(gun_yolu, **H)
        kontrol(f"{ad} depo gününü açamaz", r.status_code != 200, r.status_code)
        r = istemci.post(f"/depo/gun/{takvim.pk}/kes/", **H)
        takvim.refresh_from_db()
        kontrol(f"{ad} günü kesemez", r.status_code != 200 and takvim.durum == TeslimTakvimi.Durum.ACIK, (r.status_code, takvim.durum))

    print("— adres yardımcı uçları")
    beysehir = Mahalle.objects.filter(ilce__ad="Beyşehir").select_related("ilce").first()
    r = misafir.get(f"/adres/ilceler/?il={beysehir.ilce.il_id}", **H).json()
    kontrol("ilin ilçeleri gelir", any(x["ad"] == "Beyşehir" for x in r["secenekler"]))
    r = misafir.get(f"/adres/mahalleler/?ilce={beysehir.ilce_id}", **H).json()
    kontrol("ilçenin mahalleleri gelir", len(r["secenekler"]) >= 10, len(r["secenekler"]))
    kontrol("bozuk girdi boş liste (hata değil)",
            misafir.get("/adres/ilceler/?il=1;DROP", **H).json() == {"secenekler": []})
    r = misafir.get(f"/adres/mahalle/{beysehir.pk}/", **H)
    kontrol("mahalle bilgisi JSON", r.status_code == 200 and "yerel" in r.json(), r.status_code)
    kontrol("olmayan mahalle 404", misafir.get("/adres/mahalle/99999999/", **H).status_code == 404)

    print("— yasal metinler")
    for yol in ["/aydinlatma-metni/", "/kullanim-kosullari/", "/gizlilik-politikasi/", "/on-bilgilendirme-formu/",
                "/mesafeli-satis-sozlesmesi/", "/iptal-ve-iade/", "/gizlilik/"]:
        r = misafir.get(yol, **H)
        metin = r.content.decode()
        gorunen = re.sub(r"<[^>]+>", " ", metin)
        kontrol(f"{yol} açılır, Türkçe, 'pazar' geçmez (5.12 kuralı)",
                r.status_code == 200 and 'lang="tr"' in metin and not re.search(r"\bpazar(dan)?\b", gorunen, re.I),
                r.status_code)

# Temizlik: denemenin açtığı talepleri bırakmak sorun değil (deneme siparişi),
# ama sepeti boşalt ki başka betik dolu sepet görmesin.
Sepet.objects.filter(uye=uye, magaza=m).first().kalemler.all().delete()
print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} HATA")
