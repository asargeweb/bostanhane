"""Mobil API (/api/v1/): kimlik, vitrin, sepet, sipariş. YEREL veritabanında çalıştır, canlıda değil."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()
from django.test.utils import setup_test_environment
setup_test_environment()       # test istemcisinin adresi (testserver) kabul edilsin

from datetime import timedelta
from decimal import Decimal

from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from io import StringIO
from rest_framework.test import APIClient

from bildirim.models import Bildirim
from core.models import HizmetMahallesi, Ilce, Magaza, Mahalle, SatisAyarlari, TeslimTakvimi
from hesaplar.models import Adres, Kullanici, Rol
from katalog.models import MagazaUrun, StokHareketi
from odeme.models import OdemeIslemi
from siparis.models import Sepet, Siparis

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

SIFRE = "Bostan-Deneme-2026"
magaza = Magaza.objects.get(slug="beysehir")
ayarlar = SatisAyarlari.getir(magaza)
ayarlar.vitrin_modu = "test"; ayarlar.save()

# -- veri: açık gün, satışta ürünler, iki üye (hizmet alanında / dışında) --------
takvim = (TeslimTakvimi.objects
          .filter(hizmet_mahallesi__magaza=magaza, durum=TeslimTakvimi.Durum.ACIK,
                  kesim_zamani__gt=timezone.now())
          .order_by("tarih").first())
if takvim is None:
    takvim = (TeslimTakvimi.objects.filter(hizmet_mahallesi__magaza=magaza)
              .order_by("-tarih").first())
    takvim.durum = TeslimTakvimi.Durum.ACIK
    takvim.kesim_zamani = timezone.now() + timedelta(hours=6)
    takvim.save(update_fields=["durum", "kesim_zamani", "guncellendi"])
hizmet = takvim.hizmet_mahallesi

def satisa_ac(slug, fiyat, stok=None):
    k = MagazaUrun.objects.get(magaza=magaza, urun__slug=slug)
    k.fiyat = Decimal(fiyat); k.aktif = True; k.durum = MagazaUrun.Durum.SATISTA; k.save()
    if stok is not None:
        fark = Decimal(stok) - (k.stok or 0)
        if fark:
            k.stok_degistir(fark, StokHareketi.Tur.MAL_KABUL, aciklama="api denemesi")
    return k

domates = satisa_ac("domates", "32.90")
bal = satisa_ac("suzme-cicek-bali-850-g", "320.00", stok=10)
adetli = (MagazaUrun.objects.filter(magaza=magaza, urun__birim__kesirli=False,
                                    urun__kargo_satis=False, urun__aktif=True)
          .exclude(urun__slug__in=["domates", "suzme-cicek-bali-850-g"])
          .order_by("pk").first())
adetli = satisa_ac(adetli.urun.slug, "25.00")
domates.urun.taze_mi = True; domates.urun.save(update_fields=["taze_mi"])

def uye_hazirla(telefon, ad, mahalle):
    u = Kullanici.objects.filter(telefon=telefon).first()
    if u is None:
        u = Kullanici.objects.create_user(telefon=telefon, password=SIFRE, ad_soyad=ad, rol=Rol.UYE)
    u.set_password(SIFRE); u.is_active = True; u.save()
    u.adresler.all().delete()          # deneme üyesi yalnızca bu betiğin; sipariş adresi kopyalıyor
    Adres.objects.create(uye=u, baslik="Ev", mahalle=mahalle, acik_adres="Deneme sk. 1",
                         varsayilan=True)
    Sepet.objects.filter(uye=u).delete()
    return u

yerel = uye_hazirla("5550001101", "Api Yerel", hizmet.mahalle)
# Bütün mahallelerin hizmet kaydı var, 57si pasif: "alan dışı" = aktif kaydı olmayan.
alan_disi = Mahalle.objects.exclude(hizmet_kayitlari__aktif=True).order_by("pk").first()
kargocu = uye_hazirla("5550001102", "Api Kargo", alan_disi)

c = APIClient()

# ==========================================================================
print("— kimlik")
r = c.get("/api/v1/vitrin/")
kontrol("tokensiz uç 401", r.status_code == 401, r.status_code)
r = c.post("/api/v1/giris/", {"telefon": "0555 000 11 01", "sifre": "yanlis-sifre"}, format="json")
kontrol("yanlış şifre 400", r.status_code == 400, r.status_code)
kontrol("hata cümlesi Türkçe", "hatalı" in r.json().get("hata", ""), r.json())
r = c.post("/api/v1/giris/", {"telefon": "0555 000 11 01", "sifre": SIFRE}, format="json")
kontrol("giriş 200 (boşluklu telefonla)", r.status_code == 200, r.content[:200])
token = r.json()["token"]
kontrol("token geldi", len(token) == 40)
kontrol("üyenin adresi cevapta", len(r.json()["uye"]["adresler"]) == 1)
c.credentials(HTTP_AUTHORIZATION=f"Token {token}")
r = c.get("/api/v1/ben/")
kontrol("ben: telefon tek biçimde", r.json()["telefon"] == "5550001101", r.json())

yeni_tel = f"555{timezone.now():%H%M%S}9"[:10]
k = APIClient()
r = k.post("/api/v1/kayit/", {"telefon": yeni_tel, "ad_soyad": "Kayıt Denemesi",
                               "sifre": SIFRE, "kvkk_onayi": True}, format="json")
kontrol("kayıt: koşullar onayı yoksa 400", r.status_code == 400 and "kosullar_onayi" in r.json()["alanlar"],
        r.content[:200])
r = k.post("/api/v1/kayit/", {"telefon": yeni_tel, "ad_soyad": "Kayıt Denemesi",
                               "sifre": SIFRE, "kvkk_onayi": True, "kosullar_onayi": True},
           format="json")
kontrol("kayıt 201 + token", r.status_code == 201 and r.json().get("token"), r.content[:200])
yeni = Kullanici.objects.filter(telefon=yeni_tel).first()
kontrol("kayıtta rol üye, KVKK onayı zamanı yazıldı", yeni and yeni.rol == Rol.UYE and yeni.kvkk_onayi)
r = k.post("/api/v1/kayit/", {"telefon": yeni_tel, "ad_soyad": "İkinci", "sifre": SIFRE,
                               "kvkk_onayi": True, "kosullar_onayi": True}, format="json")
kontrol("aynı numarayla ikinci kayıt 400", r.status_code == 400)
k2 = APIClient(); tk = Kullanici.objects.get(telefon=yeni_tel).auth_token.key
k2.credentials(HTTP_AUTHORIZATION=f"Token {tk}")
r = k2.post("/api/v1/cikis/")
kontrol("çıkış 204", r.status_code == 204)
kontrol("çıkıştan sonra token geçersiz", k2.get("/api/v1/ben/").status_code == 401)
yeni.delete()

# ==========================================================================
print("— vitrin")
r = c.get("/api/v1/vitrin/")
v = r.json()
kontrol("vitrin 200", r.status_code == 200, r.content[:200])
kontrol("kanal yerel", v["kanal"] == "yerel")
kontrol("ürünler geldi", len(v["urunler"]) >= 3, len(v["urunler"]))
kontrol("teslimat dolu, kalan_saniye pozitif",
        v["teslimat"] and v["teslimat"]["kalan_saniye"] > 0, v["teslimat"])
kontrol("teslimat mahallesi üyenin mahallesi", v["teslimat"]["mahalle"] == hizmet.mahalle.ad)
kontrol("eşikler metin olarak", v["esikler"]["minimum_sepet"] == f"{ayarlar.min_sepet_tutari:.2f}")
d = next(u for u in v["urunler"] if u["slug"] == "domates")
kontrol("taze üründe tazelik metni dolu", d["taze_mi"] and d["tazelik_metni"], d)
kontrol("fiyat metin '32.90'", d["fiyat"] == "32.90", d["fiyat"])
kontrol("taze olmayanda tazelik metni boş",
        all(u["tazelik_metni"] == "" for u in v["urunler"] if not u["taze_mi"]))
kontrol("kategori sayıları ürünlerle tutuyor",
        sum(k["urun_sayisi"] for k in v["kategoriler"]) == len(v["urunler"]))
r = c.get("/api/v1/urunler/domates/")
kontrol("ürün detay 200, açıklama alanı var", r.status_code == 200 and "aciklama" in r.json())
kontrol("olmayan ürün 404", c.get("/api/v1/urunler/yok-boyle-bir-sey/").status_code == 404)

kc = APIClient(); kc.force_authenticate(user=kargocu)
v2 = kc.get("/api/v1/vitrin/").json()
kontrol("alan dışı üyede kanal kargo", v2["kanal"] == "kargo", v2.get("kanal"))
kontrol("kargo vitrininde kargoya uygun olmayan ürün YOK",
        v2["urunler"] and all(u["kargoya_uygun"] for u in v2["urunler"]),
        [u["slug"] for u in v2["urunler"] if not u["kargoya_uygun"]])
kontrol("kargo vitrininde teslim günü yok", v2["teslimat"] is None)
r = kc.post("/api/v1/sepet/kalemler/", {"urun_slug": "domates", "miktar": "1"}, format="json")
kontrol("kargo müşterisi domates ekleyemiyor (404)", r.status_code == 404, r.status_code)

# ==========================================================================
print("— sepet")
r = c.get("/api/v1/sepet/")
kontrol("boş sepet 200, hazır değil", r.status_code == 200 and not r.json()["siparise_hazir"])
r = c.post("/api/v1/sepet/kalemler/", {"urun_slug": adetli.urun.slug, "miktar": "1,5"}, format="json")
kontrol("kesirsiz birimde 1,5 reddi (400)", r.status_code == 400, r.content[:200])
# Model önce satış adımına, sonra kesirsizliğe bakıyor; iki cümle de modelin kendi cümlesi.
kontrol("ret sebebi modelden", any(m in r.json().get("hata", "") for m in ("tam sayı", "katı olmalı")),
        r.json())
r = c.post("/api/v1/sepet/kalemler/", {"urun_slug": bal.urun.slug, "miktar": 50}, format="json")
kontrol("stok üstü reddi (400)", r.status_code == 400 and "stok" in r.json()["hata"].lower(), r.content[:200])
r = c.post("/api/v1/sepet/kalemler/", {"urun_slug": "domates", "miktar": "2"}, format="json")
kontrol("domates 2 kg eklendi (201)", r.status_code == 201, r.content[:200])
s = c.post("/api/v1/sepet/kalemler/", {"urun_slug": bal.urun.slug, "miktar": 1}, format="json").json()
kontrol("sepette 2 kalem", len(s["kalemler"]) == 2)
kontrol("adres kendiliğinden seçildi", s["adres"] and s["adres"]["mahalle"]["ad"] == hizmet.mahalle.ad)
kontrol("teslim günü kendiliğinden seçildi", s["teslimat"] is not None)
kontrol("provizyon tutarı toplamdan büyük (tartılı tampon)",
        Decimal(s["provizyon_tutari"]) > Decimal(s["toplam"]), (s["provizyon_tutari"], s["toplam"]))
eksik_var = s["eksik_tutar"] is not None
kontrol("minimum altında: hazır değil + engel cümlesi",
        (not s["siparise_hazir"] and "Minimum" in (s["engel"] or "")) if eksik_var else True, s["engel"])
kalem_bal = next(k for k in s["kalemler"] if k["urun"]["slug"] == bal.urun.slug)
r = c.patch(f"/api/v1/sepet/kalemler/{kalem_bal['id']}/", {"miktar": 2}, format="json")
kontrol("kalem miktarı güncellendi", r.status_code == 200 and
        next(k for k in r.json()["kalemler"] if k["id"] == kalem_bal["id"])["miktar"] == "2.000")
s = r.json()
kontrol("minimum aşıldı → sipariş hazır", s["siparise_hazir"], s["engel"])
r = c.patch("/api/v1/sepet/", {"teslim_takvimi_id": 999999}, format="json")
kontrol("geçersiz gün seçimi 400", r.status_code == 400)
diger = Adres.objects.filter(aktif=True).exclude(uye=yerel).first()
r = c.patch("/api/v1/sepet/", {"adres_id": diger.pk}, format="json")
kontrol("başkasının adresi seçilemez (400)", r.status_code == 400)
r = c.patch("/api/v1/sepet/", {"teslim_takvimi_id": takvim.pk}, format="json")
kontrol("gün seçimi 200", r.status_code == 200 and r.json()["teslimat"]["takvim_id"] == takvim.pk,
        r.content[:200])
gecici = c.post("/api/v1/sepet/kalemler/", {"urun_slug": adetli.urun.slug, "miktar": 1}, format="json").json()
gk = next(k for k in gecici["kalemler"] if k["urun"]["slug"] == adetli.urun.slug)
r = c.delete(f"/api/v1/sepet/kalemler/{gk['id']}/")
kontrol("kalem silindi", r.status_code == 200 and len(r.json()["kalemler"]) == 2)
baskasinin = APIClient(); baskasinin.force_authenticate(user=kargocu)
kontrol("başkasının sepet kalemi 404",
        baskasinin.patch(f"/api/v1/sepet/kalemler/{kalem_bal['id']}/", {"miktar": 1},
                         format="json").status_code == 404)

# ==========================================================================
print("— sipariş")
r = c.post("/api/v1/siparisler/", {}, format="json")
kontrol("sözleşme onayı olmadan 400", r.status_code == 400 and "Mesafeli" in r.json()["hata"])

stok_once = MagazaUrun.objects.get(pk=bal.pk).stok
with override_settings(DENEME_ODEME_HATASI="51|Yetersiz bakiye"):
    r = c.post("/api/v1/siparisler/", {"on_bilgilendirme": True, "mesafeli_satis": True}, format="json")
kontrol("provizyon reddinde 402", r.status_code == 402, r.status_code)
kontrol("402'de sağlayıcının mesajı", "Yetersiz bakiye" in r.json().get("hata", ""), r.json())
s = c.get("/api/v1/sepet/").json()
kontrol("402 sonrası sepet duruyor", len(s["kalemler"]) == 2, len(s["kalemler"]))
kontrol("402 sonrası stok geri döndü", MagazaUrun.objects.get(pk=bal.pk).stok == stok_once)

bildirim_once = Bildirim.objects.count()
r = c.post("/api/v1/siparisler/", {"on_bilgilendirme": True, "mesafeli_satis": True}, format="json")
kontrol("sipariş 201", r.status_code == 201, r.content[:300])
sd = r.json()
siparis = Siparis.objects.get(numara=sd["numara"])
kontrol("provizyon satırı açıldı",
        siparis.odeme_islemleri.filter(tur=OdemeIslemi.Tur.PROVIZYON,
                                       durum=OdemeIslemi.Durum.BASARILI).exists())
kontrol("sipariş ödeme durumu 'provizyon'", siparis.odeme_durumu == Siparis.OdemeDurumu.PROVIZYON)
kontrol("'siparişiniz alındı' bildirimi gitti",
        Bildirim.objects.filter(siparis=siparis).exists() and Bildirim.objects.count() > bildirim_once)
kontrol("sepet boşaldı", c.get("/api/v1/sepet/").json()["kalemler"] == [])
kontrol("detayda durum çizgisi 5 adım, ilki tamam",
        len(sd["adimlar"]) == 5 and sd["adimlar"][0]["tamam"] and not sd["adimlar"][1]["tamam"],
        sd["adimlar"])
kontrol("deneme siparişi işaretli", sd["deneme"] is True)
kontrol("iptal edilebilir", sd["iptal_edilebilir"])
r = c.get("/api/v1/siparisler/")
kontrol("liste: sipariş ilk sırada", r.status_code == 200 and r.json()[0]["numara"] == siparis.numara)
kontrol("başkasının siparişi 404", baskasinin.get(f"/api/v1/siparisler/{siparis.numara}/").status_code == 404)

# bulunamayan kalem: tartımda 0
kalem = siparis.kalemler.get(urun_adi__icontains="Domates")
kalem.tartim_gir(0)
d = c.get(f"/api/v1/siparisler/{siparis.numara}/").json()
dk = next(k for k in d["kalemler"] if k["id"] == kalem.pk)
kontrol("bulunamayan kalem: bulunamadi true", dk["bulunamadi"] is True)
kontrol("bulunamayan kalem: düşülen tutar", dk["dusulen_tutar"] == f"{kalem.birim_fiyat * kalem.siparis_miktari:.2f}",
        dk["dusulen_tutar"])

r = c.post(f"/api/v1/siparisler/{siparis.numara}/teslim-onayi/")
kontrol("teslim edilmemiş siparişte onay 400", r.status_code == 400)
r = c.post(f"/api/v1/siparisler/{siparis.numara}/iptal/")
kontrol("iptal 200", r.status_code == 200, r.content[:200])
kontrol("iptalde çizgi 'alındı → iptal'", [a["ad"] for a in r.json()["adimlar"]] == ["alindi", "iptal"])
siparis.refresh_from_db()
kontrol("iptalde bloke çözüldü",
        siparis.odeme_islemleri.filter(tur=OdemeIslemi.Tur.BLOKE_COZ,
                                       durum=OdemeIslemi.Durum.BASARILI).exists())
kontrol("ikinci iptal 400", c.post(f"/api/v1/siparisler/{siparis.numara}/iptal/").status_code == 400)

# teslim edilmiş siparişte onay ve talep
for k in Sepet.objects.filter(uye=yerel): k.kalemler.all().delete()
c.post("/api/v1/sepet/kalemler/", {"urun_slug": bal.urun.slug, "miktar": 2}, format="json")
c.patch("/api/v1/sepet/", {"teslim_takvimi_id": takvim.pk}, format="json")
sd = c.post("/api/v1/siparisler/", {"on_bilgilendirme": True, "mesafeli_satis": True}, format="json").json()
s2 = Siparis.objects.get(numara=sd["numara"])
s2.durum = Siparis.Durum.YOLDA; s2.save(update_fields=["durum"])
s2.teslim_edildi_isaretle()
kalem_id = s2.kalemler.first().pk
r = c.post(f"/api/v1/siparisler/{s2.numara}/talep/", {"kalem_id": kalem_id, "sebep": "uydurma"}, format="json")
kontrol("tanınmayan sorun türü 400", r.status_code == 400)
r = c.post(f"/api/v1/siparisler/{s2.numara}/talep/",
           {"kalem_id": kalem_id, "sebep": "kusurlu", "aciklama": "Kavanoz çatlak geldi"}, format="json")
kontrol("talep 201", r.status_code == 201, r.content[:200])
d = c.get(f"/api/v1/siparisler/{s2.numara}/").json()
kontrol("talep detayda görünüyor", len(d["talepler"]) == 1)
kontrol("açık talepte onay beklemiyor", d["onay_bekliyor"] is False)

# ==========================================================================
# Sipariş verme, gün seçme ve iptal web görünümlerinden ortak işlevlere taşındı
# (siparis/islemler.py, vitrin_araclari.teslimat_sec). Web de aynı yoldan geçiyor mu?
print("— web ekranları ortak işlevlerle")
from django.test import Client
from django.urls import reverse
w = Client(); w.login(telefon=yerel.telefon, password=SIFRE)
Sepet.objects.filter(uye=yerel).delete()
w.post(reverse("sepete_ekle", args=[bal.pk]), {"miktar": "2"})
kontrol("web sepet açılıyor, gün kendiliğinden seçildi",
        w.get(reverse("sepet")).status_code == 200
        and Sepet.objects.get(uye=yerel, magaza=magaza).teslim_takvimi_id is not None)
w.post(reverse("teslimat_sec"), {"gun": "999999"})
kontrol("web: geçersiz gün sessizce yok sayıldı",
        Sepet.objects.get(uye=yerel, magaza=magaza).teslim_takvimi_id is not None)
w.post(reverse("teslimat_sec"), {"gun": str(takvim.pk)})
kontrol("web: gün seçimi", Sepet.objects.get(uye=yerel, magaza=magaza).teslim_takvimi_id == takvim.pk)
onay = {"on_bilgilendirme": "1", "mesafeli_satis": "1"}
with override_settings(DENEME_ODEME_HATASI="51|Yetersiz bakiye"):
    r = w.post(reverse("siparis_ver"), onay)
kontrol("web: provizyon reddinde sepete dönüş, ürünler duruyor",
        r.status_code == 302 and r["Location"].endswith(reverse("sepet"))
        and Sepet.objects.get(uye=yerel, magaza=magaza).kalemler.count() == 1, r.get("Location"))
r = w.post(reverse("siparis_ver"), onay)
kontrol("web: sipariş verildi, detaya gidiyor", r.status_code == 302 and "/siparisler/BH-" in r["Location"],
        r.get("Location"))
ws = Siparis.objects.filter(uye=yerel).order_by("-pk").first()
kontrol("web: provizyon + bildirim",
        ws.odeme_durumu == Siparis.OdemeDurumu.PROVIZYON and Bildirim.objects.filter(siparis=ws).exists())
r = w.post(reverse("siparis_iptal", args=[ws.numara]))
ws.refresh_from_db()
kontrol("web: iptal + bloke çözüldü", ws.durum == Siparis.Durum.IPTAL and
        ws.odeme_islemleri.filter(tur=OdemeIslemi.Tur.BLOKE_COZ, durum=OdemeIslemi.Durum.BASARILI).exists())

# ==========================================================================
print("— hizmet alanı ve kargo")
anonim = APIClient()
r = anonim.get(f"/api/v1/hizmet-alani/?mahalle={hizmet.mahalle_id}")
kontrol("hizmet alanı girişsiz 200", r.status_code == 200, r.content[:200])
kontrol("hizmet verilen mahalle: yerel, teslim günleri yazıyor",
        r.json()["kanal"] == "yerel" and r.json()["teslim_gunleri"] and r.json()["kargo"] is None, r.json())
r = anonim.get(f"/api/v1/hizmet-alani/?mahalle={alan_disi.pk}&ilce={alan_disi.ilce_id}")
kontrol("alan dışı mahalle: kargo, kargo henüz kapalı",
        r.json()["kanal"] == "kargo" and r.json()["kargo"]["acik"] is False, r.json())
yanlis_ilce = Ilce.objects.exclude(pk=alan_disi.ilce_id).first()
kontrol("mahalle başka ilçedeyse 400",
        anonim.get(f"/api/v1/hizmet-alani/?mahalle={alan_disi.pk}&ilce={yanlis_ilce.pk}").status_code == 400)
kontrol("mahallesiz 400", anonim.get("/api/v1/hizmet-alani/").status_code == 400)
kontrol("kargo vitrininde kargo bilgisi", v2["kargo"] is not None and v2["kargo"]["acik"] is False)
kontrol("yerel vitrinde kargo bilgisi yok", v["kargo"] is None)
r = kc.post("/api/v1/sepet/kalemler/", {"urun_slug": bal.urun.slug, "miktar": 1}, format="json")
kontrol("kargo müşterisi kargoya uygun ürünü sepete ekleyebiliyor", r.status_code == 201, r.content[:200])
kontrol("kargo sepetinde sipariş kapalı, sebebi yazıyor",
        not r.json()["siparise_hazir"] and "Kargo" in r.json()["engel"], r.json().get("engel"))
r = kc.post("/api/v1/siparisler/", {"on_bilgilendirme": True, "mesafeli_satis": True}, format="json")
kontrol("kargo siparişi reddediliyor (400)", r.status_code == 400, r.content[:200])

# ==========================================================================
print("— kurye")
from django.test import Client
from django.urls import reverse
kurye = Kullanici.objects.filter(telefon="5550001103").first() or Kullanici.objects.create_user(
    telefon="5550001103", password=SIFRE, ad_soyad="Api Kurye", rol=Rol.KURYE, magaza=magaza)
kurye.rol = Rol.KURYE; kurye.magaza = magaza; kurye.is_active = True; kurye.save()
kc2 = APIClient(); kc2.force_authenticate(user=kurye)
kontrol("üye kurye ucuna giremez (403)", c.get("/api/v1/kurye/bugun/").status_code == 403)
r = kc2.get("/api/v1/kurye/bugun/")
kontrol("kurye: bugün 200", r.status_code == 200 and "rotalar" in r.json(), r.content[:200])

# Başka mağaza (pasif, yalnızca bu deneme için) ve onun bir rotası.
ikinci, _ = Magaza.objects.get_or_create(
    slug="api-deneme-ikinci",
    defaults={"ad": "Api Deneme İkinci", "il": magaza.il, "ilce": magaza.ilce, "aktif": False})
ikinci_hm = HizmetMahallesi.objects.filter(magaza=ikinci).first() or HizmetMahallesi.objects.create(
    magaza=ikinci, mahalle=alan_disi, aktif=False)
ikinci_gun, _ = TeslimTakvimi.objects.get_or_create(
    hizmet_mahallesi=ikinci_hm, tarih=timezone.localdate() + timedelta(days=3),
    defaults={"kesim_zamani": timezone.now() + timedelta(days=2)})
kontrol("başka mağazanın rotası 404", kc2.get(f"/api/v1/kurye/rota/{ikinci_gun.pk}/").status_code == 404)

# Rotaya üç paketlenmiş sipariş: ikisi koordinatlı (uzak olan önce açıldı), biri koordinatsız.
def paketli_siparis(enlem=None, boylam=None):
    # Betik eski siparişleri doğrudan "iptal" işaretliyor (stok geri dönmüyor); stok bitmesin.
    satisa_ac(bal.urun.slug, "320.00", stok=10)
    Sepet.objects.filter(uye=yerel).delete()
    c.post("/api/v1/sepet/kalemler/", {"urun_slug": bal.urun.slug, "miktar": 2}, format="json")
    c.patch("/api/v1/sepet/", {"teslim_takvimi_id": takvim.pk}, format="json")
    numara = c.post("/api/v1/siparisler/", {"on_bilgilendirme": True, "mesafeli_satis": True},
                    format="json").json()["numara"]
    s = Siparis.objects.get(numara=numara)
    Siparis.objects.filter(pk=s.pk).update(durum=Siparis.Durum.HAZIRLANIYOR,
                                          teslim_enlem=enlem, teslim_boylam=boylam)
    return s.numara
takvim.siparisler.exclude(durum=Siparis.Durum.IPTAL).update(durum=Siparis.Durum.IPTAL)
uzak = paketli_siparis(Decimal("37.700000"), Decimal("31.800000"))
konumsuz = paketli_siparis()
yakin = paketli_siparis(Decimal("37.680000"), Decimal("31.720000"))
magaza.enlem, magaza.boylam = Decimal("37.677000"), Decimal("31.725000"); magaza.save()

r = kc2.get(f"/api/v1/kurye/rota/{takvim.pk}/")
rota = r.json()
kontrol("rota 200", r.status_code == 200, r.content[:200])
kontrol("sira_kaynagi dolu ('koordinat')", rota.get("sira_kaynagi") == "koordinat", rota.get("sira_kaynagi"))
sira = [d["numara"] for d in rota["duraklar"]]
kontrol("yakın durak önce, uzak sonra, koordinatsız en sonda", sira == [yakin, uzak, konumsuz], sira)
d0 = rota["duraklar"][0]
kontrol("durakta ad, telefon, adres, paket sayısı, tutar",
        all(d0.get(a) not in (None, "") for a in ("ad_soyad", "telefon", "acik_adres", "tutar"))
        and d0["paket_sayisi"] == 1, d0)
kontrol("yola çıkacak 3", rota["yola_cikacak"] == 3, rota["yola_cikacak"])

atanmis = Kullanici.objects.filter(telefon="5550001104").first() or Kullanici.objects.create_user(
    telefon="5550001104", password=SIFRE, ad_soyad="Api Kurye İki", rol=Rol.KURYE, magaza=magaza)
takvim.kurye = atanmis; takvim.save(update_fields=["kurye"])
kontrol("başka kuryeye atanmış rota 404", kc2.get(f"/api/v1/kurye/rota/{takvim.pk}/").status_code == 404)
takvim.kurye = None; takvim.save(update_fields=["kurye"])

bildirim_once = Bildirim.objects.count()
r = kc2.get(f"/api/v1/kurye/teslim/{yakin}/")
kontrol("tek durak (GET): harita, mühür listesi, teslim edilebilir",
        r.status_code == 200 and r.json()["harita"] == "37.680000,31.720000"
        and "paketler" in r.json() and r.json()["teslim_edilebilir"], r.content[:300])
kontrol("koordinatsız durakta harita = açık adres",
        "Mahallesi" in kc2.get(f"/api/v1/kurye/teslim/{konumsuz}/").json()["harita"])
kontrol("üye tek durağı okuyamaz (403)", c.get(f"/api/v1/kurye/teslim/{yakin}/").status_code == 403)
r = kc2.post(f"/api/v1/kurye/rota/{takvim.pk}/yola-cik/")
kontrol("yola çık: 3 sipariş", r.status_code == 200 and r.json()["yola_cikan"] == 3, r.content[:200])
kontrol("yola çıkış bildirimleri gitti", Bildirim.objects.count() >= bildirim_once + 3)
r = kc2.post(f"/api/v1/kurye/teslim/{uzak}/ulasilamadi/")
kontrol("ulaşılamadı: sebepsiz 400", r.status_code == 400 and r.json().get("hata"), r.content[:200])
kontrol("bugün ucunda dört sebep", len(kc2.get("/api/v1/kurye/bugun/").json()["ulasilamadi_sebepleri"]) == 4)
r = kc2.post(f"/api/v1/kurye/teslim/{uzak}/ulasilamadi/", {"sebep": "kapi"}, format="json")
kontrol("1. ulaşılamadı: yolda kalıyor, sayaç 1",
        r.status_code == 200 and r.json()["durum"] == "yolda" and r.json()["ulasilamadi_sayisi"] == 1,
        r.content[:200])
u = Siparis.objects.get(numara=uzak)
kontrol("iç notta sebep ve kurye", "Kapı açılmadı" in u.ic_not and kurye.ad_soyad in u.ic_not, u.ic_not)
b1 = Bildirim.objects.filter(siparis=u, istek_anahtari__endswith="ulasilamadi-1", kanal="sms").first()
kontrol("1. mesaj: 'yola çıktı' türünde, 'bugün tekrar geleceğiz'",
        b1 is not None and b1.tur == Bildirim.Tur.YOLA_CIKTI and "bugün tekrar geleceğiz" in b1.metin,
        b1 and b1.metin)
sira = [d["numara"] for d in kc2.get(f"/api/v1/kurye/rota/{takvim.pk}/").json()["duraklar"]]
kontrol("2. deneme rotanın sonuna (koordinatsızdan da sonra)", sira == [yakin, konumsuz, uzak], sira)
r = kc2.post(f"/api/v1/kurye/teslim/{yakin}/")
kontrol("teslim 200, durum teslim edildi", r.status_code == 200 and r.json()["durum"] == "teslim_edildi",
        r.content[:200])
kontrol("teslim edilmiş siparişe ikinci teslim 400", kc2.post(f"/api/v1/kurye/teslim/{yakin}/").status_code == 400)
kontrol("üye müşteri tarafında teslim edildi görüyor",
        c.get(f"/api/v1/siparisler/{yakin}/").json()["adimlar"][-1]["tamam"])
sira = [d["numara"] for d in kc2.get(f"/api/v1/kurye/rota/{takvim.pk}/").json()["duraklar"]]
kontrol("teslim edilen durak en sona", sira[-1] == yakin, sira)
kontrol("2. deneme teslim edilenden önce", sira == [konumsuz, uzak, yakin], sira)

# Web kurye ekranı da aynı ortak işlevlerden geçiyor (lojistik/islemler.py).
wk = Client(); wk.login(telefon=kurye.telefon, password=SIFRE)
kontrol("web kurye: bugün ve rota açılıyor",
        wk.get(reverse("kurye")).status_code == 200
        and wk.get(reverse("kurye_rota", args=[takvim.pk])).status_code == 200)
web_sira = [s.numara for s in wk.get(reverse("kurye_rota", args=[takvim.pk])).context["siparisler"]]
kontrol("web rota sırası API ile aynı", web_sira == sira, (web_sira, sira))
govde = wk.get(reverse("kurye_teslim", args=[uzak])).content.decode()
kontrol("web teslim ekranında dört sebep", all(x in govde for x in
        ["Kapı açılmadı", "Adres bulunamadı", "Telefon cevapsız", "Müşteri kabul etmedi"]))
wk.post(reverse("kurye_ulasilamadi", args=[uzak]))
kontrol("web: sebepsiz ulaşılamadı kaydedilmedi", Siparis.objects.get(numara=uzak).ulasilamadi_sayisi == 1)
r = wk.post(reverse("kurye_ulasilamadi", args=[uzak]), {"sebep": "telefon"})
u = Siparis.objects.get(numara=uzak)
kontrol("2. ulaşılamadı (web): teslim edilemedi, zamanı yazıldı",
        u.durum == Siparis.Durum.TESLIM_EDILEMEDI and u.teslim_edilemedi_zamani is not None, u.durum)
b2 = Bildirim.objects.filter(siparis=u, istek_anahtari__endswith="ulasilamadi-2", kanal="sms").first()
kontrol("2. mesaj: 'paketiniz depomuzda'", b2 is not None and "depomuzda" in b2.metin, b2 and b2.metin)
kontrol("teslim edilemedi rotadan düştü",
        uzak not in [d["numara"] for d in kc2.get(f"/api/v1/kurye/rota/{takvim.pk}/").json()["duraklar"]])
kontrol("para: çekim/iade değişmedi (ödeme defterine yeni satır yok)",
        not OdemeIslemi.objects.filter(siparis=u, olusturuldu__gte=u.teslim_edilemedi_zamani).exists())
d = c.get(f"/api/v1/siparisler/{uzak}/").json()
kontrol("müşteri: son adım 'Teslim edilemedi…'", d["adimlar"][-1]["ad"] == "teslim_edilemedi", d["adimlar"][-1])
kontrol("müşteri: sorun bildirebilir (talep açılabilir)", d["talep_acilabilir"], d.get("talep_engeli"))
r = c.post(f"/api/v1/siparisler/{uzak}/talep/", {"sebep": "diger", "aciklama": "evdeydim"}, format="json")
kontrol("müşteri: talep açıldı (mevcut iade yolu)", r.status_code == 201, r.content[:200])
kontrol("teslim edilemedi siparişe ulaşılamadı 400",
        kc2.post(f"/api/v1/kurye/teslim/{uzak}/ulasilamadi/", {"sebep": "kapi"}, format="json").status_code == 400)
r = wk.post(reverse("kurye_teslim_et", args=[konumsuz]))
kontrol("web kurye: teslim edildi",
        Siparis.objects.get(numara=konumsuz).durum == Siparis.Durum.TESLIM_EDILDI)
r = wk.post(reverse("kurye_teslim_et", args=[konumsuz]))
kontrol("web kurye: ikinci teslim reddi teslim ekranına döner",
        r.status_code == 302 and reverse("kurye_teslim", args=[konumsuz]) in r["Location"])

print("— dünden kalanlar")
kontrol("boşken web'de başlık yok", "Dünden kalanlar" not in wk.get(reverse("kurye")).content.decode())
dun, _ = TeslimTakvimi.objects.get_or_create(
    hizmet_mahallesi=takvim.hizmet_mahallesi, tarih=timezone.localdate() - timedelta(days=1),
    defaults={"kesim_zamani": timezone.now() - timedelta(days=2)})
TeslimTakvimi.objects.filter(pk=dun.pk).update(kurye=None)
kalan = paketli_siparis()
Siparis.objects.filter(numara=kalan).update(teslim_takvimi=dun, durum=Siparis.Durum.YOLDA)
kontrol("API: dünden kalan listede",
        kalan in [x["numara"] for x in kc2.get("/api/v1/kurye/bugun/").json()["dunden_kalanlar"]])
govde = wk.get(reverse("kurye")).content.decode()
kontrol("web: 'Dünden kalanlar' başlığı ve sipariş", "Dünden kalanlar" in govde and kalan in govde)
Siparis.objects.filter(numara=kalan).update(durum=Siparis.Durum.TESLIM_EDILEMEDI)
kontrol("teslim edilemedi dünden kalanlara girmez",
        kalan not in [x["numara"] for x in kc2.get("/api/v1/kurye/bugun/").json()["dunden_kalanlar"]])
Siparis.objects.filter(numara=kalan).update(durum=Siparis.Durum.IPTAL)

# ==========================================================================
print("— teslim kodu")
from siparis.teslim_onayi import otomatik_onaylanacaklar
takvim.siparisler.exclude(durum__in=[Siparis.Durum.IPTAL, Siparis.Durum.TESLIM_EDILDI]) \
    .update(durum=Siparis.Durum.IPTAL)
kodlu = paketli_siparis()
kodsuz = paketli_siparis()
yanlisli = paketli_siparis()
d = c.get(f"/api/v1/siparisler/{kodlu}/").json()
kontrol("müşteri detayında teslim kodu var", d["teslim_kodu"] and len(d["teslim_kodu"]) == 16, d["teslim_kodu"])
kontrol("kurye durağında teslim kodu YOK",
        all("teslim_kodu" not in x for x in kc2.get(f"/api/v1/kurye/rota/{takvim.pk}/").json()["duraklar"]))
kontrol("her siparişin kodu farklı",
        len({Siparis.objects.get(numara=n).teslim_kodu for n in (kodlu, kodsuz, yanlisli)}) == 3)
kc2.post(f"/api/v1/kurye/rota/{takvim.pk}/yola-cik/")
r = kc2.post(f"/api/v1/kurye/teslim/{yanlisli}/", {"teslim_kodu": d["teslim_kodu"]}, format="json")
kontrol("başka siparişin koduyla teslim 400", r.status_code == 400, r.content[:200])
kontrol("yanlış kodda sipariş hâlâ yolda", Siparis.objects.get(numara=yanlisli).durum == Siparis.Durum.YOLDA)
r = kc2.post(f"/api/v1/kurye/teslim/{kodlu}/", {"teslim_kodu": d["teslim_kodu"]}, format="json")
kontrol("doğru kodla teslim: kodla_onaylandi true", r.status_code == 200 and r.json()["kodla_onaylandi"],
        r.content[:200])
sk = Siparis.objects.get(numara=kodlu)
kontrol("kodla teslimde onay o anda yazıldı", sk.onay_zamani is not None and sk.kodla_onaylandi)
r = kc2.post(f"/api/v1/kurye/teslim/{kodsuz}/", {}, format="json")
ss = Siparis.objects.get(numara=kodsuz)
kontrol("kodsuz teslim yine çalışıyor, onay bekliyor",
        r.status_code == 200 and ss.durum == Siparis.Durum.TESLIM_EDILDI
        and not ss.kodla_onaylandi and ss.onay_zamani is None)
gelecek = timezone.now() + timedelta(days=3)
adaylar = {s.numara for s in otomatik_onaylanacaklar(simdi=gelecek)}
kontrol("otomatik onay kodsuz siparişi alıyor, kodla onaylananı almıyor",
        kodsuz in adaylar and kodlu not in adaylar, (kodsuz in adaylar, kodlu in adaylar))
kontrol("teslimden sonra müşteri detayında kod gizli",
        c.get(f"/api/v1/siparisler/{kodlu}/").json()["teslim_kodu"] is None)

# ==========================================================================
print("— mühür (paket)")
import re
from siparis.models import Paket
depocu = Kullanici.objects.filter(telefon="5550001105").first() or Kullanici.objects.create_user(
    telefon="5550001105", password=SIFRE, ad_soyad="Api Depocu", rol=Rol.PAKETLEME, magaza=magaza)
depocu.rol = Rol.PAKETLEME; depocu.magaza = magaza; depocu.is_active = True; depocu.save()
wd = Client(); wd.login(telefon=depocu.telefon, password=SIFRE)

def tartilmis(numara):
    s = Siparis.objects.get(numara=numara)
    for k in s.kalemler.all():
        k.teslim_miktari = k.siparis_miktari
        k.save(update_fields=["teslim_miktari"])
    Siparis.objects.filter(pk=s.pk).update(durum=Siparis.Durum.KESILDI)
    return numara

p1 = tartilmis(paketli_siparis())
p2 = tartilmis(paketli_siparis())
wd.post(reverse("depo_hazir", args=[p1]))
wd.post(reverse("depo_hazir", args=[p2]))
m1 = list(Paket.objects.filter(siparis__numara=p1).values_list("muhur_no", flat=True))
m2 = list(Paket.objects.filter(siparis__numara=p2).values_list("muhur_no", flat=True))
kontrol("hazır deyince bir mühür üretildi", len(m1) == 1 and len(m2) == 1, (m1, m2))
kontrol("mühür biçimi BH-0000", all(re.fullmatch(r"BH-\d{4,}", m) for m in m1 + m2), m1 + m2)
kontrol("numara mağaza içinde artıyor", int(m2[0][3:]) == int(m1[0][3:]) + 1, (m1, m2))
Siparis.objects.filter(numara=p1).update(durum=Siparis.Durum.KESILDI)
wd.post(reverse("depo_hazir", args=[p1]))
kontrol("ikinci kez hazır: yeni mühür açılmadı", Paket.objects.filter(siparis__numara=p1).count() == 1)
Siparis.objects.filter(numara=p1).update(durum=Siparis.Durum.HAZIRLANIYOR)
durak = next(d for d in kc2.get(f"/api/v1/kurye/rota/{takvim.pk}/").json()["duraklar"] if d["numara"] == p1)
kontrol("kurye durağında mühür no", durak["paketler"] == [{"muhur_no": m1[0]}], durak.get("paketler"))
kontrol("müşteri detayında mühür no",
        c.get(f"/api/v1/siparisler/{p1}/").json()["paketler"] == [{"muhur_no": m1[0]}])
kontrol("web kurye teslim ekranında mühür no",
        m1[0] in wk.get(reverse("kurye_teslim", args=[p1])).content.decode())

# ==========================================================================
print("— coğrafya ve mahalle talebi (girişsiz)")
from core.models import IlgiKaydi
g = APIClient()
r = g.get("/api/v1/cografya/")
iller = r.json().get("iller", [])
konya = next((i for i in iller if i["ad"] == "Konya"), None)
kontrol("iller girişsiz 200, Konya listede", r.status_code == 200 and konya is not None, r.content[:200])
r = g.get(f"/api/v1/cografya/?il={konya['id']}")
bey = next((i for i in r.json()["ilceler"] if i["ad"] == "Beyşehir"), None)
kontrol("Konya ilçeleri, Beyşehir var", bey is not None)
r = g.get(f"/api/v1/cografya/?ilce={bey['id']}")
mahs = r.json()["mahalleler"]
kontrol("Beyşehir mahalleleri 70", len(mahs) == 70, len(mahs))
talep_veri = {"il": konya["id"], "ilce": alan_disi.ilce_id, "mahalle": alan_disi.pk,
              "ad_soyad": "Talep Denemesi", "telefon": "5550001199", "kvkk_onayi": True}
IlgiKaydi.objects.filter(telefon="5550001199").delete()
r = g.post("/api/v1/mahalle-talebi/", {**talep_veri, "kvkk_onayi": False}, format="json")
kontrol("aydınlatma onayı yoksa 400", r.status_code == 400 and "kvkk_onayi" in r.json().get("alanlar", {}), r.content[:300])
r = g.post("/api/v1/mahalle-talebi/", talep_veri, format="json")
kontrol("alan dışı mahalle talebi 201 alindi", r.status_code == 201 and r.json()["sonuc"] == "alindi", r.content[:300])
r = g.post("/api/v1/mahalle-talebi/", talep_veri, format="json")
kontrol("aynı talep ikinci kez: yeni kayıt yok", r.status_code == 200 and r.json()["sonuc"] == "zaten_var"
        and IlgiKaydi.objects.filter(telefon="5550001199").count() == 1)
r = g.post("/api/v1/mahalle-talebi/", {**talep_veri, "ilce": hizmet.mahalle.ilce_id,
                                         "mahalle": hizmet.mahalle_id}, format="json")
kontrol("hizmet alanındaki mahalle: zaten geliyoruz, kayıt yok", r.json().get("sonuc") == "zaten_geliyoruz"
        and IlgiKaydi.objects.filter(telefon="5550001199").count() == 1, r.content[:300])
kontrol("kaynak 'mobil uygulama'", IlgiKaydi.objects.get(telefon="5550001199").kaynak == "mobil uygulama")
IlgiKaydi.objects.filter(telefon="5550001199").delete()
# Web sayfası aynı ortak işlevi çağırıyor: davranışı değişmedi mi
from django.test import Client
w = Client()
web_veri = {**talep_veri, "kvkk": "on"}
r = w.post("/mahalleme-gelin/", web_veri)
kontrol("web: talep kaydı açıldı, sayfaya dönüyor", r.status_code == 302 and r.url.endswith("/mahalleme-gelin/")
        and IlgiKaydi.objects.filter(telefon="5550001199", kaynak="mahalleme gelin sayfası").count() == 1, r)
w.post("/mahalleme-gelin/", web_veri)
kontrol("web: ikinci kez yeni kayıt yok", IlgiKaydi.objects.filter(telefon="5550001199").count() == 1)
r = w.post("/mahalleme-gelin/", {**web_veri, "ilce": hizmet.mahalle.ilce_id, "mahalle": hizmet.mahalle_id})
kontrol("web: hizmet alanındaki mahalle vitrine yönlenir", r.status_code == 302 and "mahalleme" not in r.url, r)
IlgiKaydi.objects.filter(telefon="5550001199").delete()

# ==========================================================================
print("— site dili, rozetler, test şeridi (talimat 05.12 E)")
from bostanhane.urls import YASAL_SAYFALAR
ws = Client(); ws.login(telefon=yerel.telefon, password=SIFRE)
govde = ws.get(reverse("vitrin")).content.decode()
kontrol("web vitrininde taze rozeti (api/metinler'den)", "hap taze" in govde and "O sabah" in govde)
kontrol("web vitrininde kargo rozeti", "Kargoya uygun" in govde)
kontrol("web vitrininde 'alınır' yok", "alınır" not in govde)
for ad in ["vitrin", "sepet"]:
    kontrol(f"test şeridi var: {ad}", "test-serit" in ws.get(reverse(ad)).content.decode())
for adres in ["/mahalleme-gelin/"] + ["/" + a for a, _, _ in YASAL_SAYFALAR]:
    r = ws.get(adres)
    kontrol(f"test şeridi yok: {adres}", r.status_code == 200 and "test-serit" not in r.content.decode(),
            r.status_code)
from api.metinler import ADIMLAR
kontrol("durum çizgisinde 'alınıyor' yok", not any("alınıyor" in a[1] for a in ADIMLAR))

# ==========================================================================
print("— hesabım ve adresler (talimat 05.12-2 §4)")
au = uye_hazirla("5550001106", "Api Adres", hizmet.mahalle)
au.adresler.all().delete()
ac = APIClient(); ac.force_authenticate(user=au)
kontrol("adres listesi boş", ac.get("/api/v1/adresler/").json()["adresler"] == [])
mh = hizmet.mahalle
r = ac.post("/api/v1/adresler/", {"baslik": "Ev", "il": mh.ilce.il_id, "ilce": mh.ilce_id,
                                   "mahalle": mh.pk, "acik_adres": "Deneme sk.", "bina_no": "5",
                                   "kat": "2", "daire": "4"}, format="json")
kontrol("adres eklendi (201), ilk adres varsayılan, teslim günü yazıyor",
        r.status_code == 201 and r.json()["adres"]["varsayilan"] and "teslim günü" in r.json()["mesaj"],
        r.content[:300])
ev = r.json()["adres"]["id"]
kontrol("çıktıda il_id / ilce_id", r.json()["adres"]["il_id"] == mh.ilce.il_id
        and r.json()["adres"]["ilce_id"] == mh.ilce_id)
r = ac.post("/api/v1/adresler/", {"baslik": "ev", "il": mh.ilce.il_id, "ilce": mh.ilce_id,
                                   "mahalle": mh.pk, "acik_adres": "x"}, format="json")
kontrol("aynı başlık reddedildi (web formuyla aynı kural)",
        r.status_code == 400 and "baslik" in r.json()["alanlar"], r.content[:200])
# Yerelde mahalle listesi yalnız Beyşehir'de; olmayan numara da aynı kuraldan geçer.
r = ac.post("/api/v1/adresler/", {"baslik": "İş", "il": mh.ilce.il_id, "ilce": mh.ilce_id,
                                   "mahalle": 999999, "acik_adres": "x"}, format="json")
kontrol("ilçede olmayan mahalle reddedildi", r.status_code == 400 and "mahalle" in r.json()["alanlar"],
        r.content[:200])
r = ac.post("/api/v1/adresler/", {"baslik": "İş", "il": alan_disi.ilce.il_id,
                                   "ilce": alan_disi.ilce_id, "mahalle": alan_disi.pk,
                                   "acik_adres": "İş sk."}, format="json")
kontrol("kurye gitmeyen mahalleye adres: kaydedildi, 'kurye gitmiyor' yazıyor",
        r.status_code == 201 and "kurye gitmiyor" in r.json()["mesaj"]
        and not r.json()["adres"]["yerel_teslimat_var"], r.content[:300])
is_ = r.json()["adres"]["id"]
r = ac.patch(f"/api/v1/adresler/{ev}/", {"kat": "3"}, format="json")
kontrol("düzenleme: yalnız gönderilen alan değişti",
        r.status_code == 200 and r.json()["adres"]["kat"] == "3" and r.json()["adres"]["bina_no"] == "5",
        r.content[:200])
r = ac.post(f"/api/v1/adresler/{is_}/varsayilan/")
kontrol("varsayılan değişti, tek varsayılan",
        r.status_code == 200 and au.adresler.filter(varsayilan=True).count() == 1
        and au.adresler.get(pk=is_).varsayilan)
kontrol("başkasının adresi 404", c.patch(f"/api/v1/adresler/{ev}/", {"kat": "9"}, format="json").status_code == 404)
r = ac.delete(f"/api/v1/adresler/{is_}/")
kontrol("silme: kapatıldı (kayıt duruyor), varsayılan Ev'e geçti",
        r.status_code == 204 and Adres.objects.filter(pk=is_, aktif=False).exists()
        and au.adresler.get(pk=ev).varsayilan)
kontrol("listede yalnız Ev", [a["id"] for a in ac.get("/api/v1/adresler/").json()["adresler"]] == [ev])
r = ac.post("/api/v1/sifre/", {"eski_sifre": "yanlis", "yeni_sifre": "Yeni-Sifre-2026"}, format="json")
kontrol("şifre: eski yanlışsa 400", r.status_code == 400 and "eski_sifre" in r.json()["alanlar"], r.content[:200])
r = ac.post("/api/v1/sifre/", {"eski_sifre": SIFRE, "yeni_sifre": "123"}, format="json")
kontrol("şifre: zayıf şifre 400", r.status_code == 400 and "yeni_sifre" in r.json()["alanlar"], r.content[:200])
r = ac.post("/api/v1/sifre/", {"eski_sifre": SIFRE, "yeni_sifre": "Yeni-Sifre-2026"}, format="json")
au.refresh_from_db()
kontrol("şifre değişti", r.status_code == 200 and au.check_password("Yeni-Sifre-2026"), r.content[:200])
# Web Adreslerim de aynı işlevlerden: ekle, varsayılan, sil.
wa = Client(); wa.force_login(au)
r = wa.post(reverse("adres_ekle"), {"baslik": "Annem", "il": mh.ilce.il_id, "ilce": mh.ilce_id,
                                     "mahalle": mh.pk, "acik_adres": "Annem sk."})
anne = au.adresler.filter(baslik="Annem", aktif=True).first()
kontrol("web: adres eklendi", r.status_code == 302 and anne is not None)
wa.post(reverse("adres_varsayilan", args=[anne.pk]))
kontrol("web: varsayılan yapıldı", au.adresler.get(pk=anne.pk).varsayilan)
wa.post(reverse("adres_sil", args=[anne.pk]))
kontrol("web: silindi, varsayılan sıradakine geçti",
        not Adres.objects.get(pk=anne.pk).aktif and au.adresler.filter(aktif=True, varsayilan=True).count() == 1)

# ==========================================================================
print("— uygulama akışı: kayıt (adresli) → sipariş → iptal (talimat 05.12-3 §5)")
def akis_uyesi(son):
    # Son hane ayırt edici: eskiden 10 haneye kesilince düşüyordu ve hızlı makinede
    # (CI) aynı saniyedeki iki üye aynı numarayı alıp birbirini silmeye çalışıyordu.
    tel = f"5559{timezone.now():%M%S}{son}0"[:10]
    Kullanici.objects.filter(telefon=tel).delete()
    k = APIClient()
    r = k.post("/api/v1/kayit/", {"telefon": tel, "ad_soyad": "Akış Denemesi", "sifre": SIFRE,
                                   "kvkk_onayi": True, "kosullar_onayi": True}, format="json")
    k.credentials(HTTP_AUTHORIZATION=f"Token {r.json()['token']}")
    return k, Kullanici.objects.get(telefon=tel)
ak, au2 = akis_uyesi("1")
# Uygulamanın kayıt adım 3'ü: token gelir gelmez ilk adres.
r = ak.post("/api/v1/adresler/", {"baslik": "Ev", "il": mh.ilce.il_id, "ilce": mh.ilce_id, "mahalle": mh.pk,
                                   "acik_adres": "Akış sk.", "bina_no": "3", "kat": "1", "daire": "2"}, format="json")
kontrol("kayıttan hemen sonra adres açıldı, varsayılan", r.status_code == 201 and r.json()["adres"]["varsayilan"],
        r.content[:200])
kontrol("ben: uye_tarihi var, adres listede", ak.get("/api/v1/ben/").json().get("uye_tarihi")
        and len(ak.get("/api/v1/ben/").json()["adresler"]) == 1)
kontrol("vitrin açılıyor", ak.get("/api/v1/vitrin/").status_code == 200)
kontrol("ürün açılıyor", ak.get(f"/api/v1/urunler/{bal.urun.slug}/").status_code == 200)
satisa_ac(bal.urun.slug, "320.00", stok=10)
sp = ak.post("/api/v1/sepet/kalemler/", {"urun_slug": bal.urun.slug, "miktar": 2}, format="json").json()
kontrol("sepette adres kendiliğinden seçili", sp["adres"] and sp["adres"]["baslik"] == "Ev", sp.get("adres"))
sp = ak.patch("/api/v1/sepet/", {"teslim_takvimi_id": takvim.pk}, format="json").json()
kontrol("teslim günü seçildi, sipariş hazır", sp["siparise_hazir"], sp.get("engel"))
r = ak.post("/api/v1/siparisler/", {"on_bilgilendirme": True, "mesafeli_satis": True}, format="json")
kontrol("sipariş verildi (201)", r.status_code == 201, r.content[:200])
no = r.json()["numara"]
kontrol("siparişlerim + detay", any(x["numara"] == no for x in ak.get("/api/v1/siparisler/").json())
        and ak.get(f"/api/v1/siparisler/{no}/").status_code == 200)
r = ak.post(f"/api/v1/siparisler/{no}/iptal/")
kontrol("iptal edildi", r.status_code == 200 and r.json()["durum"] == "iptal", r.content[:200])

print("— uygulama akışı: adressiz üye → sepetten adres → sipariş (Ersin'in tıkandığı yol)")
bk, bu = akis_uyesi("2")
sp = bk.post("/api/v1/sepet/kalemler/", {"urun_slug": bal.urun.slug, "miktar": 2}, format="json").json()
kontrol("adressiz: sepette adres yok, sipariş hazır değil", sp["adres"] is None and not sp["siparise_hazir"],
        sp.get("engel"))
r = bk.post("/api/v1/adresler/", {"baslik": "Ev", "il": mh.ilce.il_id, "ilce": mh.ilce_id, "mahalle": mh.pk,
                                   "acik_adres": "Sepetten sk."}, format="json")
yeni_adres = r.json()["adres"]["id"]
sp = bk.patch("/api/v1/sepet/", {"adres_id": yeni_adres}, format="json").json()
kontrol("adres formundan dönünce sepette o adres seçili", sp["adres"] and sp["adres"]["id"] == yeni_adres)
sp = bk.patch("/api/v1/sepet/", {"teslim_takvimi_id": takvim.pk}, format="json").json()
r = bk.post("/api/v1/siparisler/", {"on_bilgilendirme": True, "mesafeli_satis": True}, format="json")
kontrol("adressiz üye uygulamadan çıkmadan sipariş verdi", r.status_code == 201, r.content[:200])
bk.post(f"/api/v1/siparisler/{r.json()['numara']}/iptal/")
# Web'den eklenen adres uygulamada da görünür (Ersin'in deneme hesabı böyle).
wb = Client(); wb.force_login(bu)
wb.post(reverse("adres_ekle"), {"baslik": "Web", "il": mh.ilce.il_id, "ilce": mh.ilce_id, "mahalle": mh.pk,
                                 "acik_adres": "Webden sk."})
kontrol("web'den eklenen adres uygulamanın listesinde",
        "Web" in [a["baslik"] for a in bk.get("/api/v1/adresler/").json()["adresler"]])

print("— Hesabım: bilgilerim · şifre · çıkış · yeniden giriş")
r = bk.patch("/api/v1/ben/", {"ad_soyad": "Akış Düzeltildi", "eposta": "akis@ornek.com"}, format="json")
kontrol("bilgilerim düzeltildi", r.status_code == 200 and r.json()["ad_soyad"] == "Akış Düzeltildi"
        and r.json()["eposta"] == "akis@ornek.com", r.content[:200])
bu.refresh_from_db()
izin_once = bu.duyuru_izni
r = bk.patch("/api/v1/ben/", {"ad_soyad": ""}, format="json")
kontrol("boş ad reddedildi (400)", r.status_code == 400 and "ad_soyad" in r.json()["alanlar"], r.content[:200])
bu.refresh_from_db()
kontrol("kampanya izni PATCH'te korunuyor", bu.duyuru_izni == izin_once)
r = bk.post("/api/v1/sifre/", {"eski_sifre": SIFRE, "yeni_sifre": "Akis-Yeni-2026"}, format="json")
kontrol("şifre değişti", r.status_code == 200, r.content[:200])
# Şifre değişince eski token silinir, cevaptaki yenisi kullanılır (uygulama da öyle yapıyor).
kontrol("şifre değişince eski token geçmez", bk.get("/api/v1/ben/").status_code == 401)
bk.credentials(HTTP_AUTHORIZATION=f"Token {r.json().get('token')}")
kontrol("çıkış 204", bk.post("/api/v1/cikis/").status_code == 204)
r = APIClient().post("/api/v1/giris/", {"telefon": bu.telefon, "sifre": "Akis-Yeni-2026"}, format="json")
kontrol("yeni şifreyle yeniden giriş", r.status_code == 200 and r.json().get("token"), r.content[:200])
# Şifre değişince web oturumu düşer (Django oturum özeti); yeniden giriliyor.
wb.force_login(Kullanici.objects.get(pk=bu.pk))
r = wb.post(reverse("hesabim"), {"bilgiler": "1", "ad_soyad": "Webden Ad", "eposta": ""})
bu.refresh_from_db()
kontrol("web Hesabım da aynı kuraldan (ad değişti)", r.status_code == 302 and bu.ad_soyad == "Webden Ad")

# ==========================================================================
print("— hesap silme (talimat 05.12-5 B.1)")
from rest_framework.authtoken.models import Token as _Token
from siparis.models import Siparis as _Siparis
hk, hu = akis_uyesi("3")
hk.post("/api/v1/adresler/", {"baslik": "Ev", "il": mh.ilce.il_id, "ilce": mh.ilce_id, "mahalle": mh.pk,
                               "acik_adres": "Silinecek sk."}, format="json")
hk.post("/api/v1/sepet/kalemler/", {"urun_slug": bal.urun.slug, "miktar": 2}, format="json")
hk.patch("/api/v1/sepet/", {"teslim_takvimi_id": takvim.pk}, format="json")
r = hk.post("/api/v1/siparisler/", {"on_bilgilendirme": True, "mesafeli_satis": True}, format="json")
sil_no = r.json()["numara"]
r = hk.post("/api/v1/hesap-sil/", {"sifre": "yanlis"}, format="json")
kontrol("yanlış şifreyle kapatılmaz (400)", r.status_code == 400 and "Şifre" in r.json()["hata"], r.content[:200])
r = hk.post("/api/v1/hesap-sil/", {"sifre": SIFRE}, format="json")
kontrol("açık siparişte kapatılmaz, sunucu sipariş numarasını söyler",
        r.status_code == 400 and sil_no in r.json()["hata"] and "iptal" in r.json()["hata"], r.content[:200])
hk.post(f"/api/v1/siparisler/{sil_no}/iptal/")
eski_tel = hu.telefon
r = hk.post("/api/v1/hesap-sil/", {"sifre": SIFRE}, format="json")
kontrol("hesap kapatıldı (200) ve yasal saklama cümlesi döndü",
        r.status_code == 200 and "yasal saklama" in r.json()["mesaj"], r.content[:200])
hu.refresh_from_db()
kontrol("giriş kapalı, telefon/e-posta/ad anonim, şifre kullanılamaz",
        not hu.is_active and hu.telefon != eski_tel and hu.telefon.startswith("0") and hu.eposta == ""
        and hu.ad_soyad == "Silinmiş üye" and not hu.has_usable_password())
kontrol("adresler kapandı, token silindi",
        not hu.adresler.filter(aktif=True).exists() and not _Token.objects.filter(user=hu).exists())
kontrol("sipariş (fatura kaydı) duruyor, kendi ad/telefon kopyasıyla",
        _Siparis.objects.filter(numara=sil_no, uye=hu).exclude(teslim_telefon="").exists())
kontrol("eski token artık geçersiz (401)", hk.get("/api/v1/ben/").status_code == 401)
r = APIClient().post("/api/v1/kayit/", {"telefon": eski_tel, "ad_soyad": "Yeniden Gelen", "sifre": SIFRE,
                                       "kvkk_onayi": True, "kosullar_onayi": True}, format="json")
kontrol("aynı numarayla yeniden üye olunabiliyor", r.status_code == 201, r.content[:200])
Kullanici.objects.filter(telefon=eski_tel).delete()
_kc = APIClient(); _kc.force_authenticate(kurye)
r = _kc.post("/api/v1/hesap-sil/", {"sifre": SIFRE}, format="json"); kurye.refresh_from_db()
kontrol("personel hesabı bu yolla kapatılamaz", r.status_code == 400 and kurye.is_active, r.content[:200])
kontrol("site: girişsiz /hesap-silme/ açılıyor ve nasıl silineceğini anlatıyor",
        "Nasıl silerim" in Client().get("/hesap-silme/").content.decode())
wk, wu = akis_uyesi("4")
wc = Client(); wc.force_login(wu)
r = wc.post("/hesap-silme/", {"sifre": SIFRE})
kontrol("site: onay kutusu işaretlenmeden kapatmaz", r.status_code == 200 and Kullanici.objects.get(pk=wu.pk).is_active)
r = wc.post("/hesap-silme/", {"sifre": SIFRE, "onay": "1"})
wu.refresh_from_db()
kontrol("site: şifre + onayla hesap kapandı", r.status_code == 200 and not wu.is_active and "kapatıldı" in r.content.decode())

# ==========================================================================
print("— genel")
cikti = StringIO()
call_command("makemigrations", "--check", "--dry-run", stdout=cikti)
kontrol("makemigrations --check: No changes detected", "No changes detected" in cikti.getvalue(),
        cikti.getvalue())

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} HATA")
