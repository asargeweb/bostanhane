"""Ödeme: provizyon → tartım → çekim, iptal, iade, çift çekim koruması, deneme sağlayıcı kilidi."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()

from datetime import timedelta
from decimal import Decimal
from django.utils import timezone
from django.core.exceptions import ImproperlyConfigured, ValidationError

from core.models import Magaza, SatisAyarlari, TeslimTakvimi
from katalog.models import MagazaUrun, StokHareketi
from hesaplar.models import Kullanici, Rol
from siparis.models import Sepet, Siparis
from odeme.models import OdemeIslemi, siparis_ozeti, yaniti_temizle
from odeme.islemler import provizyon_al, cekim_yap, bloke_coz, iade_et
from odeme.saglayicilar import saglayici_sec

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

magaza = Magaza.objects.get(slug="beysehir")
ayarlar = SatisAyarlari.getir(magaza)
uye = Kullanici.objects.filter(rol=Rol.UYE).exclude(adresler=None).first()
# Yerelde kesim servisi çalışmadığı için kesim saati geçmiş ama hâlâ "açık"
# günler kalabiliyor; onlardan birini seçince betik "sipariş saati doldu" diye
# çöküyor (kodda sorun olmadığı hâlde). Önce kesimi ileride olan açık bir gün
# arıyoruz; öyle bir gün hiç yoksa en son günün kesimini ileriye alıyoruz.
# Böylece betik kimin veritabanında çalışırsa çalışsın geçiyor.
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

domates = MagazaUrun.objects.get(magaza=magaza, urun__slug="domates")
domates.fiyat = Decimal("32.90"); domates.aktif = True; domates.save()
bal = MagazaUrun.objects.get(magaza=magaza, urun__slug="suzme-cicek-bali-850-g")
bal.fiyat = Decimal("320.00"); bal.aktif = True; bal.save()
if (bal.stok or 0) < 10:
    bal.stok_degistir(10 - (bal.stok or 0), StokHareketi.Tur.MAL_KABUL, aciklama="ödeme denemesi")

def siparis_ac():
    takvim.durum = TeslimTakvimi.Durum.ACIK
    takvim.save(update_fields=["durum", "guncellendi"])
    s, _ = Sepet.objects.get_or_create(uye=uye, magaza=magaza)
    s.kalemler.all().delete()
    s.teslim_takvimi = takvim; s.adres = uye.varsayilan_adres; s.save()
    s.ekle(domates, "1.5")
    s.ekle(bal, 2)
    return s.siparise_cevir(kullanici=uye)

print("— provizyon")
siparis = siparis_ac()
print(f"       {siparis.numara} · toplam {siparis.toplam} · bloke {siparis.provizyon_tutari}")
islem = provizyon_al(siparis, kullanici=uye)
siparis.refresh_from_db()
kontrol("provizyon başarılı", islem.basarili_mi, islem.hata_mesaji)
kontrol("işlem numarası geldi", islem.saglayici_islem_no.startswith("DENEME-PRV"))
kontrol("tutar siparişin bloke tutarı", islem.tutar == siparis.provizyon_tutari)
kontrol("sipariş ödeme durumu 'provizyon'",
        siparis.odeme_durumu == Siparis.OdemeDurumu.PROVIZYON, siparis.odeme_durumu)
kontrol("para HENÜZ çekilmedi", siparis.cekilen_tutar in (None, Decimal("0.00")),
        siparis.cekilen_tutar)

print("— çift çekim koruması")
ikinci = provizyon_al(siparis, kullanici=uye)
kontrol("ikinci provizyon yeni kayıt açmadı", ikinci.pk == islem.pk)
kontrol("toplam provizyon kaydı 1",
        siparis.odeme_islemleri.filter(tur=OdemeIslemi.Tur.PROVIZYON).count() == 1)

print("— tartım, sonra çekim")
kalem = siparis.kalemler.filter(urun_adi__icontains="Domates").first()
kalem.tartim_gir(Decimal("1.430"), kullanici=uye)
siparis.refresh_from_db()
print(f"       tartım sonrası toplam {siparis.toplam} (bloke {siparis.provizyon_tutari})")
cekim = cekim_yap(siparis, kullanici=uye)
siparis.refresh_from_db()
kontrol("çekim başarılı", cekim.basarili_mi, cekim.hata_mesaji)
kontrol("çekilen = tartım sonrası toplam", cekim.tutar == siparis.toplam, cekim.tutar)
kontrol("çekilen bloke'den küçük", cekim.tutar < islem.tutar)
kontrol("çekim provizyona bağlı", cekim.kaynak_islem_id == islem.pk)
kontrol("ödeme durumu 'çekildi'", siparis.odeme_durumu == Siparis.OdemeDurumu.CEKILDI)
kontrol("siparişte çekilen tutar yazıldı", siparis.cekilen_tutar == cekim.tutar)

print("— blokeyi aşan çekim reddediliyor")
try:
    cekim_yap(siparis, tutar=islem.tutar + Decimal("100"))
    kontrol("blokeyi aşan çekim reddedilmeli", False)
except ValidationError as e:
    kontrol("blokeyi aşan çekim reddedildi", "bloke edilenden" in " ".join(e.messages))

print("— çekim sonrası bloke çözme reddediliyor")
try:
    bloke_coz(siparis)
    kontrol("çekim sonrası bloke çözme reddedilmeli", False)
except ValidationError as e:
    kontrol("çekim sonrası bloke çözme reddedildi", "iade gerekir" in " ".join(e.messages))

print("— kısmi iade")
iade1 = iade_et(siparis, Decimal("30.00"), kullanici=uye, sebep="Maydanoz ezik geldi")
siparis.refresh_from_db()
kontrol("kısmi iade başarılı", iade1.basarili_mi)
kontrol("ödeme durumu 'kısmi iade'",
        siparis.odeme_durumu == Siparis.OdemeDurumu.KISMI_IADE, siparis.odeme_durumu)
kontrol("çekilen tutar düştü", siparis.cekilen_tutar == cekim.tutar - Decimal("30.00"),
        siparis.cekilen_tutar)

print("— kalandan fazla iade reddediliyor")
try:
    iade_et(siparis, cekim.tutar)
    kontrol("fazla iade reddedilmeli", False)
except ValidationError as e:
    kontrol("fazla iade reddedildi", "kalandan" in " ".join(e.messages))

print("— iade sipariş satırını kilitleyerek başlar (aynı anda iki iade kararı)")
# SQLite FOR UPDATE yazmıyor, yarış burada kurulamıyor; kilidin istendiğini doğruluyoruz.
from unittest import mock
from django.db.models.query import QuerySet
kilitlenen = []
_asil = QuerySet.select_for_update
def _kaydet(qs, *a, **k):
    kilitlenen.append(qs.model)
    return _asil(qs, *a, **k)
with mock.patch.object(QuerySet, "select_for_update", _kaydet):
    try:
        iade_et(siparis, cekim.tutar)   # kalandan fazla: reddedilir, defter değişmez
    except ValidationError:
        pass
kontrol("iade_et sipariş satırını kilitliyor", Siparis in kilitlenen, kilitlenen)

print("— tam iade")
kalan = cekim.tutar - Decimal("30.00")
iade2 = iade_et(siparis, kalan, kullanici=uye, sebep="Müşteri memnun kalmadı")
siparis.refresh_from_db()
kontrol("ikinci iade başarılı", iade2.basarili_mi)
kontrol("ödeme durumu 'iade edildi'",
        siparis.odeme_durumu == Siparis.OdemeDurumu.IADE, siparis.odeme_durumu)
kontrol("çekilen tutar sıfırlandı", siparis.cekilen_tutar == Decimal("0.00"),
        siparis.cekilen_tutar)
kontrol("iki ayrı iade kaydı var",
        siparis.odeme_islemleri.filter(tur=OdemeIslemi.Tur.IADE).count() == 2)

print("— defter özeti")
ozet = siparis_ozeti(siparis)
kontrol("özet: bloke doğru", ozet["bloke"] == islem.tutar, ozet["bloke"])
kontrol("özet: çekilen sıfır (hepsi iade)", ozet["cekilen"] == Decimal("0.00"), ozet["cekilen"])
kontrol("özet: iade toplamı çekilen kadar", ozet["iade"] == cekim.tutar, ozet["iade"])

print("— iptal edilen siparişte bloke çözme")
siparis2 = siparis_ac()
p2 = provizyon_al(siparis2, kullanici=uye)
coz = bloke_coz(siparis2, kullanici=uye, sebep="Müşteri iptal etti")
siparis2.refresh_from_db()
kontrol("bloke çözüldü", coz.basarili_mi)
kontrol("ödeme durumu 'bekliyor'",
        siparis2.odeme_durumu == Siparis.OdemeDurumu.BEKLIYOR, siparis2.odeme_durumu)
kontrol("çözme sonrası çekim reddediliyor", True)
try:
    cekim_yap(siparis2)
    kontrol("çözülmüş blokede çekim reddedilmeli", False)
except ValidationError as e:
    kontrol("çözülmüş blokede çekim reddedildi", "blokesi çözülmüş" in " ".join(e.messages))

print("— provizyonsuz çekim reddediliyor")
siparis3 = siparis_ac()
try:
    cekim_yap(siparis3)
    kontrol("provizyonsuz çekim reddedilmeli", False)
except ValidationError as e:
    kontrol("provizyonsuz çekim reddedildi", "provizyon yok" in " ".join(e.messages))

print("— kart bilgisi yanıttan temizleniyor")
kirli = {"status": "success", "cardNumber": "4111111111111111",
         "nested": {"cvv": "123", "expiryMonth": "12", "ok": 1},
         "liste": [{"card_number": "5555"}]}
temiz = yaniti_temizle(kirli)
kontrol("kart numarası silindi", temiz["cardNumber"] == "***")
kontrol("iç içe cvv silindi", temiz["nested"]["cvv"] == "***")
kontrol("iç içe son kullanma silindi", temiz["nested"]["expiryMonth"] == "***")
kontrol("listedeki kart silindi", temiz["liste"][0]["card_number"] == "***")
kontrol("zararsız alan duruyor", temiz["status"] == "success" and temiz["nested"]["ok"] == 1)

print("— vitrin açıkken deneme sağlayıcı kilidi")
eski = ayarlar.vitrin_modu
ayarlar.vitrin_modu = SatisAyarlari.VitrinModu.ACIK
ayarlar.save(update_fields=["vitrin_modu", "guncellendi"])
try:
    saglayici_sec(magaza)
    kontrol("vitrin açıkken deneme sağlayıcı reddedilmeli", False)
except ImproperlyConfigured as e:
    kontrol("vitrin açıkken deneme sağlayıcı reddedildi", "deneme" in str(e))
ayarlar.vitrin_modu = eski
ayarlar.save(update_fields=["vitrin_modu", "guncellendi"])
kontrol("test modunda deneme sağlayıcı çalışıyor", saglayici_sec(magaza).ad == "deneme")

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} hata")
