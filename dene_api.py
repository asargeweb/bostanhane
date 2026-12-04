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
from core.models import Magaza, Mahalle, SatisAyarlari, TeslimTakvimi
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
print("— genel")
cikti = StringIO()
call_command("makemigrations", "--check", "--dry-run", stdout=cikti)
kontrol("makemigrations --check: No changes detected", "No changes detected" in cikti.getvalue(),
        cikti.getvalue())

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} HATA")
