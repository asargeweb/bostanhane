"""
Web'den baştan sona sipariş akışı (gece kalite turu 12.12): sepete ekle → teslimat
seç → sipariş ver → depoda günü kes → toplama/tartım → hazır → kurye yola çıkar →
teslim et. Bu uçların (sepet/teslimat, sepet/siparis-ver, depo/toplama, kurye/teslim-et)
web üzerinden hiç testi yoktu; iş kuralları modelde denenmişti, ekranlar değil.

Ayrıca: sözleşme kutuları, yanlış adres/gün, başka mağaza/kurye yalıtımı, tartım
girdisi doğrulaması, tartılmamışken "hazır" denememesi.
"""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()
from django.test.utils import setup_test_environment
setup_test_environment()

from datetime import timedelta
from decimal import Decimal

from django.test import Client, override_settings
from django.utils import timezone

from core.models import Magaza, SatisAyarlari, TeslimTakvimi
from hesaplar.models import Adres, Kullanici, Rol
from katalog.models import MagazaUrun, StokHareketi
from odeme.models import OdemeIslemi
from siparis.models import Sepet, Siparis
from siparis.vitrin_araclari import siradaki_teslimler

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

H = dict(HTTP_HOST="localhost")
m = Magaza.objects.get(slug="beysehir")
ayar = SatisAyarlari.getir(m)
kontrol("vitrin test modunda (deneme siparişi açık)", ayar is not None and ayar.test_modunda_mi,
        getattr(ayar, "vitrin_modu", None))

# Yerel teslimatı olan adresi bulunan bir üye.
uye = next(k for k in Kullanici.objects.filter(rol=Rol.UYE, is_active=True).order_by("pk")
           if k.varsayilan_adres and k.varsayilan_adres.hizmet_mahallesi
           and k.varsayilan_adres.hizmet_mahallesi.magaza_id == m.pk)
diger = Kullanici.objects.filter(rol=Rol.UYE, is_active=True).exclude(pk=uye.pk).first()
paketleme = Kullanici.objects.filter(rol=Rol.PAKETLEME, magaza=m, is_active=True).first()
kurye = (Kullanici.objects.filter(rol=Rol.KURYE, magaza=m, is_active=True)
         .exclude(telefon="5550009988").order_by("pk").first())
# Atama kuralını denemek için ikinci kurye (deneme veritabanında; gerçek veri değil).
kurye2, _ = Kullanici.objects.get_or_create(
    telefon="5550009988", defaults=dict(ad_soyad="Deneme Kurye İki", rol=Rol.KURYE, magaza=m))
kontrol("deneme kişileri hazır", all([uye, diger, paketleme, kurye, kurye2]))

hm = uye.varsayilan_adres.hizmet_mahallesi
def acik_gunler():
    gunler = siradaki_teslimler(hm)
    if not gunler:   # yerelde kesim servisi yok: en son günün kesimini ileri al
        t = TeslimTakvimi.objects.filter(hizmet_mahallesi=hm).order_by("-tarih").first()
        t.durum = TeslimTakvimi.Durum.ACIK
        t.kesim_zamani = timezone.now() + timedelta(hours=6)
        t.save(update_fields=["durum", "kesim_zamani", "guncellendi"])
        gunler = siradaki_teslimler(hm)
    return gunler
gunler = acik_gunler()
takvim = gunler[0]
# Bu denemede kurye ataması temiz başlasın.
takvim.kurye = None; takvim.save(update_fields=["kurye", "guncellendi"])

bal = MagazaUrun.objects.get(magaza=m, urun__slug="suzme-cicek-bali-850-g")
bal.fiyat = Decimal("320.00"); bal.aktif = True; bal.save()
if (bal.stok or 0) < 10:
    bal.stok_degistir(10 - (bal.stok or 0), StokHareketi.Tur.MAL_KABUL, aciklama="web sipariş denemesi")

# Başka üyenin adresi (teslimat seçiminde denenecek).
yabanci_adres = Adres.objects.filter(aktif=True).exclude(uye=uye).first()

with override_settings(ALLOWED_HOSTS=["localhost"]):
    sahip = Client(); sahip.force_login(uye)
    misafir = Client()

    print("— sepet ve teslimat seçimi")
    Sepet.objects.filter(uye=uye, magaza=m).delete()
    r = sahip.post(f"/sepet/ekle/{bal.pk}/", {"miktar": "2"}, **H)
    sepet = Sepet.objects.get(uye=uye, magaza=m)
    kontrol("sepete ekle 302, kalem var", r.status_code == 302 and sepet.kalemler.count() == 1, r.status_code)
    kontrol("sepete ekle GET kabul edilmez", sahip.get(f"/sepet/ekle/{bal.pk}/", **H).status_code == 405)
    r = sahip.get("/sepet/", **H)
    sepet.refresh_from_db()
    kontrol("sepet açılınca varsayılan adres ve ilk gün oturur",
            r.status_code == 200 and sepet.adres_id == uye.varsayilan_adres.pk and sepet.teslim_takvimi_id == takvim.pk,
            (r.status_code, sepet.adres_id, sepet.teslim_takvimi_id))
    kontrol("sepette ürün görünür", bal.urun.ad in r.content.decode())
    if yabanci_adres:
        sahip.post("/sepet/teslimat/", {"adres": str(yabanci_adres.pk)}, **H)
        sepet.refresh_from_db()
        kontrol("başkasının adresi seçilemez (sessizce yok sayılır)", sepet.adres_id == uye.varsayilan_adres.pk, sepet.adres_id)
    baska_gun = TeslimTakvimi.objects.exclude(pk__in=[g.pk for g in gunler]).first()
    if baska_gun:
        sahip.post("/sepet/teslimat/", {"gun": str(baska_gun.pk)}, **H)
        sepet.refresh_from_db()
        kontrol("mahallenin olmayan/kesilmiş günü seçilemez", sepet.teslim_takvimi_id == takvim.pk, sepet.teslim_takvimi_id)
    r = sahip.post("/sepet/teslimat/", {"adres": "abc", "gun": "1 OR 1=1"}, **H)
    kontrol("bozuk seçim 302, hata yok", r.status_code == 302, r.status_code)
    r = misafir.post("/sepet/teslimat/", {"gun": str(takvim.pk)}, **H)
    kontrol("girişsiz teslimat seçemez (yönlenir)", r.status_code == 302 and "/sepet/" not in r["Location"], r.get("Location"))

    print("— sipariş ver")
    once = Siparis.objects.filter(uye=uye).count()
    r = sahip.post("/sepet/siparis-ver/", {"on_bilgilendirme": "1"}, follow=True, **H)
    kontrol("sözleşme kutusu işaretsizse sipariş yok", Siparis.objects.filter(uye=uye).count() == once
            and "Mesafeli" in r.content.decode())
    kontrol("sipariş ver GET kabul edilmez", sahip.get("/sepet/siparis-ver/", **H).status_code == 405)
    r = misafir.post("/sepet/siparis-ver/", {"on_bilgilendirme": "1", "mesafeli_satis": "1"}, **H)
    kontrol("girişsiz sipariş veremez", r.status_code == 302
            and Siparis.objects.filter(uye=uye).count() == once, r.status_code)
    r = sahip.post("/sepet/siparis-ver/", {"on_bilgilendirme": "1", "mesafeli_satis": "1"}, **H)
    sip = Siparis.objects.filter(uye=uye).order_by("-pk").first()
    kontrol("sipariş oluştu ve detayına yönlendi",
            r.status_code == 302 and Siparis.objects.filter(uye=uye).count() == once + 1
            and sip.numara in r["Location"], (r.status_code, r.get("Location")))
    kontrol("sipariş ALINDI, takvim ve adres doğru",
            sip.durum == Siparis.Durum.ALINDI and sip.teslim_takvimi_id == takvim.pk, sip.durum)
    kontrol("provizyon defterde", OdemeIslemi.objects.filter(siparis=sip).exists())
    kontrol("sepet boşaldı", not Sepet.objects.filter(uye=uye, magaza=m, kalemler__isnull=False).exists())
    r = sahip.post("/sepet/siparis-ver/", {"on_bilgilendirme": "1", "mesafeli_satis": "1"}, **H)
    kontrol("boş sepetle ikinci sipariş çıkmaz", Siparis.objects.filter(uye=uye).count() == once + 1)

    print("— depo: kesim, toplama, tartım, hazır")
    p = Client(raise_request_exception=False); p.force_login(paketleme)
    r = p.get(f"/depo/toplama/{sip.numara}/", **H)
    kontrol("kesilmemiş günde toplama açılmaz", r.status_code == 302 and f"/depo/gun/{takvim.pk}/" in r["Location"], r.status_code)
    r = p.post(f"/depo/gun/{takvim.pk}/kes/", **H)
    takvim.refresh_from_db()
    kontrol("paketleme kesim saatinden önce kesemez", takvim.durum == TeslimTakvimi.Durum.ACIK, takvim.durum)
    takvim.kesim_zamani = timezone.now() - timedelta(minutes=1)
    takvim.save(update_fields=["kesim_zamani", "guncellendi"])
    r = p.post(f"/depo/gun/{takvim.pk}/kes/", **H)
    takvim.refresh_from_db(); sip.refresh_from_db()
    kontrol("kesim saati geçince paketleme keser", takvim.durum == TeslimTakvimi.Durum.KESILDI
            and sip.durum == Siparis.Durum.KESILDI, (takvim.durum, sip.durum))
    r = p.get(f"/depo/toplama/{sip.numara}/", **H)
    kontrol("toplama ekranı açılır", r.status_code == 200 and sip.numara in r.content.decode(), r.status_code)
    kalem = sip.kalemler.first()
    yol = f"/depo/toplama/{sip.numara}/kalem/{kalem.pk}/"
    r = p.post(f"/depo/toplama/{sip.numara}/hazir/", **H)
    sip.refresh_from_db()
    kontrol("tartılmamışken hazır denemez", sip.durum == Siparis.Durum.KESILDI, sip.durum)
    for ad, deger in [("harf", "iki"), ("eksi", "-1"), ("kesirli adet", "1,5"),
                      ("NaN", "NaN"), ("Infinity", "Infinity")]:
        kod = p.post(yol, {"miktar": deger}, **H).status_code
        kontrol(f"tartım 500 vermez: {ad}", kod != 500, kod)
        kalem.refresh_from_db()
        kontrol(f"tartım reddedilir: {ad}", kalem.teslim_miktari is None, kalem.teslim_miktari)
    kontrol("tartım GET kabul edilmez", p.get(yol, **H).status_code == 405)
    r = p.post(yol, {"miktar": "2"}, **H)
    kalem.refresh_from_db()
    kontrol("tartım girilir", kalem.teslim_miktari == Decimal("2"), kalem.teslim_miktari)
    r = p.post(f"/depo/toplama/{sip.numara}/hazir/", **H)
    sip.refresh_from_db()
    kontrol("hazır → HAZIRLANIYOR, mühür ve çekim",
            sip.durum == Siparis.Durum.HAZIRLANIYOR and sip.hazirlandi_zamani is not None
            and OdemeIslemi.objects.filter(siparis=sip, tur=OdemeIslemi.Tur.CEKIM).exists(), sip.durum)
    r = p.post(f"/depo/toplama/{sip.numara}/hazir/", **H)
    kontrol("ikinci hazır işe yaramaz, tek çekim",
            OdemeIslemi.objects.filter(siparis=sip, tur=OdemeIslemi.Tur.CEKIM).count() == 1)
    p.post(yol, {"miktar": "1"}, **H)
    kalem.refresh_from_db()
    sip.refresh_from_db()
    kontrol("para çekildikten sonra tartım değişmez, tutar çekilenle aynı",
            kalem.teslim_miktari == Decimal("2") and sip.toplam == sip.cekilen_tutar,
            (kalem.teslim_miktari, sip.toplam, sip.cekilen_tutar))
    r = p.get(f"/depo/toplama/{sip.numara}/", **H)
    kontrol("para çekildikten sonra tartım kutusu gösterilmez", yol not in r.content.decode())
    for ad, istemci in [("üye", sahip), ("kurye", None)]:
        if istemci is None:
            istemci = Client(); istemci.force_login(kurye)
        kontrol(f"{ad} toplama ekranını açamaz", istemci.get(f"/depo/toplama/{sip.numara}/", **H).status_code != 200)

    print("— kurye: atama yalıtımı, yola çıkış, teslim")
    k1 = Client(); k1.force_login(kurye)
    k2 = Client(); k2.force_login(kurye2)
    takvim.kurye = kurye; takvim.save(update_fields=["kurye", "guncellendi"])
    kontrol("atanan kurye rotayı açar", k1.get(f"/kurye/rota/{takvim.pk}/", **H).status_code == 200)
    kontrol("başka kurye rotayı açamaz (404)", k2.get(f"/kurye/rota/{takvim.pk}/", **H).status_code == 404)
    kontrol("başka kurye teslim sayfasını açamaz (adres kişisel veri)",
            k2.get(f"/kurye/teslim/{sip.numara}/", **H).status_code == 404)
    r = k2.post(f"/kurye/teslim/{sip.numara}/teslim-et/", **H)
    sip.refresh_from_db()
    kontrol("başka kurye teslim edemez", r.status_code == 404 and sip.durum == Siparis.Durum.HAZIRLANIYOR, r.status_code)
    r = k2.post(f"/kurye/rota/{takvim.pk}/yola-cik/", **H)
    sip.refresh_from_db()
    kontrol("başka kurye yola çıkaramaz", r.status_code == 404 and sip.durum == Siparis.Durum.HAZIRLANIYOR, r.status_code)
    r = k1.post(f"/kurye/rota/{takvim.pk}/yola-cik/", **H)
    sip.refresh_from_db()
    kontrol("atanan kurye yola çıkarır → YOLDA", sip.durum == Siparis.Durum.YOLDA, sip.durum)
    r = k1.get(f"/kurye/teslim/{sip.numara}/", **H)
    kontrol("teslim sayfası açılır", r.status_code == 200 and sip.teslim_ad_soyad in r.content.decode(), r.status_code)
    kontrol("teslim GET ile kaydedilmez", k1.get(f"/kurye/teslim/{sip.numara}/teslim-et/", **H).status_code == 405)
    bayat_teslim = Siparis.objects.get(pk=sip.pk)      # ikinci dokunuşun gördüğü eski hâl
    r = k1.post(f"/kurye/teslim/{sip.numara}/teslim-et/", **H)
    sip.refresh_from_db()
    kontrol("teslim edildi", sip.durum == Siparis.Durum.TESLIM_EDILDI and sip.teslim_zamani is not None, sip.durum)
    r = k1.post(f"/kurye/teslim/{sip.numara}/teslim-et/", follow=True, **H)
    kontrol("ikinci teslim reddedilir", "teslime açık değil" in r.content.decode())
    from bildirim.models import Bildirim
    from django.core.exceptions import ValidationError
    from lojistik.islemler import teslim_kaydet
    from siparis.islemler import teslim_edildi_yap
    ilk_teslim = sip.teslim_zamani
    try:
        teslim_kaydet(bayat_teslim); ikinci = "geçti"
    except ValidationError:
        ikinci = "reddedildi"
    sip.refresh_from_db()
    kontrol("çift dokunuş (eski nesne): ikinci teslim reddedilir, teslim zamanı ezilmez",
            ikinci == "reddedildi" and sip.teslim_zamani == ilk_teslim, (ikinci, sip.teslim_zamani, ilk_teslim))
    kontrol("panel: teslim edilmiş sipariş yeniden işaretlenmez",
            teslim_edildi_yap(Siparis.objects.get(pk=sip.pk)) is False)
    sip.refresh_from_db()
    kontrol("müşteriye tek 'teslim edildi' mesajı",
            Bildirim.objects.filter(siparis=sip, tur=Bildirim.Tur.TESLIM_EDILDI).count() == 1,
            Bildirim.objects.filter(siparis=sip, tur=Bildirim.Tur.TESLIM_EDILDI).count())
    r = k1.post(f"/kurye/teslim/{sip.numara}/ulasilamadi/", {"sebep": "kapi"}, **H)
    sip.refresh_from_db()
    kontrol("teslim edilmişe 'ulaşılamadı' yazılmaz", sip.durum == Siparis.Durum.TESLIM_EDILDI, sip.durum)
    kontrol("üye kurye ekranını açamaz", sahip.get("/kurye/", **H).status_code != 200)

    print("— üye tarafı")
    r = sahip.get(f"/hesabim/siparisler/{sip.numara}/", **H)
    kontrol("üye teslim edilen siparişi görür, teslim onayı sunulur",
            r.status_code == 200 and "teslim-onayi" in r.content.decode(), r.status_code)

print("— çift karar: aynı talebi aynı anda açan iki istek iadeyi iki kez göndermez")
from django.core.exceptions import ValidationError
from talep.islemler import karara_bagla, talep_ac
from talep.models import Talep
yon = (Kullanici.objects.filter(rol=Rol.MAGAZA_YONETICISI, magaza=m).first()
       or Kullanici.objects.filter(is_superuser=True).first())
t = talep_ac(sip, uye, Talep.Tur.KUSURLU, "Kavanoz kırık geldi.")
ilk, bayat = Talep.objects.get(pk=t.pk), Talep.objects.get(pk=t.pk)
karara_bagla(ilk, Talep.Durum.KISMI, yon, "Kısmi iade yaptık", iade_tutari=Decimal("100"))
try:
    karara_bagla(bayat, Talep.Durum.KISMI, yon, "Kısmi iade yaptık", iade_tutari=Decimal("100")); ikinci = "geçti"
except ValidationError:
    ikinci = "reddedildi"
iadeler = OdemeIslemi.objects.filter(siparis=sip, tur=OdemeIslemi.Tur.IADE, durum="basarili").count()
kontrol("ikinci karar reddedilir, tek iade", ikinci == "reddedildi" and iadeler == 1, (ikinci, iadeler))

print("— sorun fotoğrafı: tahmin edilemez ad, talep başına en çok 3")
import io, tempfile
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from talep.models import TalepGorseli

def resim(ad):
    b = io.BytesIO(); Image.new("RGB", (4, 4), "red").save(b, "PNG")
    return SimpleUploadedFile(ad, b.getvalue(), content_type="image/png")

with tempfile.TemporaryDirectory() as medya, override_settings(
        DEBUG=True, MEDIA_ROOT=medya,
        STORAGES={"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                  "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}):
    fc = Client(); fc.force_login(uye)
    adres = f"/hesabim/siparisler/{sip.numara}/sorun/"
    fc.post(adres, {"tur": "kusurlu", "aciklama": "Ezik geldi.",
                    "fotograflar": [resim("IMG_20261212_101010.png"), resim("image.png")]}, **H)
    acik = Talep.objects.filter(siparis=sip, durum=Talep.Durum.ACIK).first()
    adlar = [g.gorsel.name for g in acik.gorseller.all()] if acik else []
    kontrol("iki fotoğraf kaydedildi", len(adlar) == 2, adlar)
    kontrol("telefonun verdiği ad dosya adında yok",
            adlar and not any("IMG_" in a or "image" in a for a in adlar) and all(a.endswith(".png") for a in adlar), adlar)
    fc.post(adres, {"tur": "kusurlu", "aciklama": "Bir de bunlar.",
                    "fotograflar": [resim("a.png"), resim("b.png")]}, **H)
    kontrol("ikinci gönderim açık talebi 3'ün üstüne çıkaramaz",
            TalepGorseli.objects.filter(talep=acik).count() == 2,
            TalepGorseli.objects.filter(talep=acik).count())
    fc.post(adres, {"tur": "kusurlu", "aciklama": "Son bir tane.", "fotograflar": [resim("c.png")]}, **H)
    kontrol("toplam 3'e kadar eklenir", TalepGorseli.objects.filter(talep=acik).count() == 3)
    for g in TalepGorseli.objects.filter(talep=acik): g.gorsel.delete(save=False)
    TalepGorseli.objects.filter(talep=acik).delete()

print("— çift iptal: ikinci istek stoğu bir daha geri vermez")
from siparis.islemler import musteri_iptal
from odeme.islemler import provizyon_al
takvim.refresh_from_db()
gun2 = acik_gunler()[0]
s2, _ = Sepet.objects.get_or_create(uye=uye, magaza=m); s2.kalemler.all().delete()
s2.adres = uye.varsayilan_adres; s2.teslim_takvimi = gun2; s2.save()
s2.ekle(bal, 2)
sip3 = s2.siparise_cevir(kullanici=uye); provizyon_al(sip3, kullanici=uye)
ilk, bayat = Siparis.objects.get(pk=sip3.pk), Siparis.objects.get(pk=sip3.pk)   # iki istek, aynı anda okunmuş
bal.refresh_from_db(); once_stok = bal.stok
musteri_iptal(ilk, uye)
try:
    musteri_iptal(bayat, uye); ikinci = "geçti"
except Exception as e:
    ikinci = type(e).__name__
bal.refresh_from_db()
kontrol("ikinci iptal reddedilir, stok yalnız bir kez döner",
        ikinci == "ValidationError" and bal.stok == once_stok + 2, (ikinci, once_stok, bal.stok))

print("— kesim ile iptal aynı anda: kesim iptali ezmez")
from siparis.models import gunu_kes
gun3 = acik_gunler()[0]
s3, _ = Sepet.objects.get_or_create(uye=uye, magaza=m); s3.kalemler.all().delete()
s3.adres = uye.varsayilan_adres; s3.teslim_takvimi = gun3; s3.save(); s3.ekle(bal, 2)
sip4 = s3.siparise_cevir(kullanici=uye); provizyon_al(sip4, kullanici=uye)
kesimin_listesi = list(gun3.siparisler.filter(durum=Siparis.Durum.ALINDI))   # kesim önce okudu
musteri_iptal(Siparis.objects.get(pk=sip4.pk), uye)                          # sonra müşteri iptal etti
ezildi = [x.kesildi_isaretle() for x in kesimin_listesi if x.pk == sip4.pk]
sip4.refresh_from_db()
kontrol("iptal edilen sipariş KESILDI'ye dönmez", sip4.durum == Siparis.Durum.IPTAL and ezildi == [False],
        (sip4.durum, ezildi))
bayat_gun = TeslimTakvimi.objects.get(pk=gun3.pk)
gunu_kes(TeslimTakvimi.objects.get(pk=gun3.pk))
try:
    gunu_kes(bayat_gun); ikinci_kesim = "geçti"
except Exception as e:
    ikinci_kesim = type(e).__name__
kontrol("aynı gün ikinci kez kesilemez (eski nesneyle bile)", ikinci_kesim == "ValidationError", ikinci_kesim)

print("— sepet miktarı: NaN / Infinity / çok büyük sayı 500 vermez")
from rest_framework.test import APIClient
from siparis.models import SepetKalemi
mc = Client(raise_request_exception=False); mc.force_login(uye)
ac = APIClient(raise_request_exception=False); ac.force_authenticate(uye)
mu_bal = bal
kodlar = []
for d in ["NaN", "sNaN", "Infinity", "1e999"]:
    kodlar.append(mc.post(f"/sepet/ekle/{mu_bal.pk}/", {"miktar": d}, **H).status_code)
    kodlar.append(ac.post("/api/v1/sepet/kalemler/", {"urun_slug": mu_bal.urun.slug, "miktar": d},
                          format="json", **H).status_code)
kalem_ = SepetKalemi.objects.filter(sepet__uye=uye).first()
if kalem_:
    for d in ["NaN", "sNaN", "Infinity", "1e999"]:
        kodlar.append(mc.post(f"/sepet/kalem/{kalem_.pk}/", {"miktar": d}, **H).status_code)
        kodlar.append(ac.patch(f"/api/v1/sepet/kalemler/{kalem_.pk}/", {"miktar": d},
                               format="json", **H).status_code)
kontrol("hiçbir istek 500 vermez", kalem_ is not None and 500 not in kodlar, kodlar)
kontrol("API okunamayan miktara 400 der", kodlar[1] == 400, kodlar[1])
SepetKalemi.objects.filter(sepet__uye=uye).delete()
from katalog.admin import fiyat_oku, sayi_oku_sessiz
def _fiyat(d):
    try: return fiyat_oku(d)
    except ValueError: return "red"
kontrol("panel fiyat/stok okuyucu NaN/Infinity'yi reddeder",
        [_fiyat(d) for d in ("NaN", "Infinity")] == ["red", "red"]
        and [sayi_oku_sessiz(d) for d in ("NaN", "Infinity")] == [None, None])

print("— kayıt numarası: '²' ya da çok uzun sayı 500 vermez")
from core.araclar import kimlik_oku
kontrol("kimlik_oku: '²', '١', uzun sayı, boşluklu",
        [kimlik_oku(d) for d in ("²", "١", "9" * 23, " 42 ", "", None, "4a")] == [None, None, None, 42, None, None, None])
anonim = Client(raise_request_exception=False)
kodlar = [anonim.get(y, **H).status_code for y in (
    "/adres/ilceler/?il=%C2%B2", "/adres/mahalleler/?ilce=%C2%B2",
    "/adres/ilceler/?il=99999999999999999999999")]
uc = Client(raise_request_exception=False); uc.force_login(uye)
kodlar += [uc.post("/sepet/teslimat/", {"adres": "²", "gun": "²"}, **H).status_code,
           uc.post("/sepet/teslimat/", {"adres": "9" * 23, "gun": "9" * 23}, **H).status_code,
           uc.post("/hesabim/adresler/yeni/", {"il": "²", "ilce": "²", "mahalle": "²"}, **H).status_code]
if yon:
    py = Client(raise_request_exception=False); py.force_login(yon)
    kodlar.append(py.get("/panel/urunler/?kategori=%C2%B2", **H).status_code)
api_anonim = APIClient(raise_request_exception=False)
kodlar += [api_anonim.get(f"/api/v1/cografya/?{q}=99999999999999999999999", **H).status_code for q in ("il", "ilce")]
kodlar.append(api_anonim.get("/api/v1/hizmet-alani/?mahalle=%C2%B2", **H).status_code)
kontrol("hiçbiri 500 vermez (herkese açık adres uçları dahil)", 500 not in kodlar, kodlar)

# Deneme veritabanını sonraki denemelere temiz bırak.
takvim.kurye = None; takvim.save(update_fields=["kurye", "guncellendi"])

print(f"\nSONUÇ: {'hepsi geçti' if hata == 0 else f'{hata} hata'}")
raise SystemExit(1 if hata else 0)
