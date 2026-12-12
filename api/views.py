"""
Mobil uygulamanın API'si — `/api/v1/`.

**Bu dosyada iş kuralı yok.** Sepet kuralları modelde (`Sepet.ekle`, `siparise_hazir_mi`),
sipariş verme ve iptal `siparis/islemler.py`'de, teslim onayı `siparis/teslim_onayi.py`'de,
talep `talep/islemler.py`'de. Web ekranları da aynı işlevleri çağırıyor; burada yalnızca
istek okunuyor ve cevap yazılıyor. Bir kural eksik gelirse buraya yazılmaz, ortak yere
taşınır — yoksa web ile uygulama ayrışır.

Hata cevabı her yerde aynı biçimde: `{"hata": "Türkçe cümle", "alanlar": {...}}`.
Cümleler modelden geliyor ("500 g'dan az olamaz" gibi); uygulama olduğu gibi gösterir.
"""

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response

from core.araclar import kimlik_oku
from core.models import Il, Ilce, Mahalle, SatisAyarlari
from django.contrib.auth.forms import PasswordChangeForm

from hesaplar import giris_siniri
from hesaplar.forms import GirisFormu, KayitFormu, MahallemeGelinFormu
from hesaplar.islemler import (adres_kapat, adres_kaydet, bilgileri_guncelle, hesap_kapat, adres_sonuc_metni,
                               adres_varsayilan_yap, mahalle_talebi_kaydet)
from hesaplar.models import Adres, Rol
from katalog.models import Kategori
from katalog.views import vitrindeki_kayitlar
from lojistik.islemler import (TESLIM_EDILECEK, ULASILAMADI_SEBEPLERI, bugunun_rotalari, duraklari_sirala,
                               dunden_kalanlar, gorulebilen_rotalar, rota_siparisleri,
                               teslim_kaydet, ulasilamadi_yaz, yola_cikar)
from siparis.islemler import OdemeAlinamadi, musteri_iptal, siparis_ver
from siparis.models import Kanal, Sepet, SepetKalemi, Siparis
from siparis.teslim_onayi import teslimi_onayla
from siparis.vitrin_araclari import (aktif_magaza, siradaki_teslimler, teslimat_sec,
                                     teslimati_tazele)
from talep.islemler import talep_ac
from talep.models import Talep

from . import cikti

KURYE_ROLLERI = {Rol.KURYE, Rol.MAGAZA_YONETICISI}


# -- yardımcılar --------------------------------------------------------------
def hata(mesaj, kod=status.HTTP_400_BAD_REQUEST, **ek):
    return Response({"hata": mesaj, **ek}, status=kod)


def dogrulama_hatasi(istisna, kod=status.HTTP_400_BAD_REQUEST):
    return hata(" ".join(istisna.messages), kod)


def form_hatasi(form, alan_adlari=None):
    """Form hatalarını tek biçime çevirir; formdaki alan adlarını API'dekilere eşler."""
    alan_adlari = alan_adlari or {}
    alanlar = {}
    for alan, mesajlar in form.errors.items():
        ad = "genel" if alan == "__all__" else alan_adlari.get(alan, alan)
        alanlar.setdefault(ad, []).extend(mesajlar)
    ilk = next(iter(alanlar.values()))[0] if alanlar else "Bilgiler eksik ya da hatalı."
    return hata(ilk, alanlar=alanlar)


EN_BUYUK_MIKTAR = Decimal("1000000")


def miktar_oku(deger):
    """'1,5' de '1.5' de 1.5 de olur. Okunamazsa None."""
    if deger is None or deger == "":
        return None
    try:
        sayi = Decimal(str(deger).replace(",", "."))
    except (InvalidOperation, ValueError):
        return None
    # "NaN", "Infinity", "1e999" Decimal'e girer ama karşılaştırma ve hesapta
    # patlar (500). Sepet satırına sığmayan değer de okunamamış sayılır.
    return sayi if sayi.is_finite() and abs(sayi) < EN_BUYUK_MIKTAR else None


def sayi_oku(deger):
    """Kayıt numarası. Çok uzun sayı veritabanında taşıyordu (500); ortak okuyucu."""
    if isinstance(deger, bool):
        return None
    return kimlik_oku(deger)


def evet_mi(deger):
    return deger is True or str(deger).lower() in ("true", "1", "evet", "on")


# -- müşterinin bağlamı -------------------------------------------------------
class Baglam:
    """
    Bu üye hangi mağazadan, hangi kanaldan alışveriş yapıyor.

    Kanal adresten gelir, uygulama seçmez: hizmet alanındaki üye her şeyi kuryeden
    alır; alan dışındaki yalnızca kargoya uygun ürünleri görür (Ersin'in kararı —
    tek kanal, tek sipariş). Adresi hiç olmayan üye vitrine `?kanal=kargo` ile
    bakabilir; adresi olan üyede bu parametre yok sayılır.
    """

    def __init__(self, request):
        self.kullanici = request.user
        self.magaza = aktif_magaza(request)
        self.ayarlar = SatisAyarlari.getir(self.magaza) if self.magaza else None
        adres = self.kullanici.varsayilan_adres
        if adres is not None:
            self.kanal = Kanal.YEREL if adres.yerel_teslimat_var else Kanal.KARGO
        else:
            self.kanal = Kanal.KARGO if request.query_params.get("kanal") == "kargo" else Kanal.YEREL
        self.adres = adres

    @property
    def vitrin_acik(self):
        return self.ayarlar is not None and self.ayarlar.vitrin_gorunur_mu(self.kullanici)

    def urunler(self):
        kayitlar = vitrindeki_kayitlar(self.magaza)
        if self.kanal == Kanal.KARGO:
            kayitlar = kayitlar.filter(urun__kargo_satis=True)
        return kayitlar

    @property
    def sepet_engeli(self):
        """Sepet kurallarından önce gelen engel."""
        if self.kanal == Kanal.KARGO:
            # Kargo siparişinin modeli (kesim saatsiz sipariş, kargo ücreti) henüz yok.
            return "Kargoyla sipariş henüz açılmadı. Bölgenize gelince haber vereceğiz."
        return None


def vitrin_kapali():
    return hata("Vitrin şu an kapalı.", status.HTTP_403_FORBIDDEN)


# ==========================================================================
# B.2 — KİMLİK
# ==========================================================================
@api_view(["POST"])
@permission_classes([AllowAny])
def giris(request):
    form = GirisFormu(request, data={"telefon": request.data.get("telefon", ""),
                                     "sifre": request.data.get("sifre", "")})
    if not form.is_valid():
        if form.sinirda:
            return hata(form.errors["__all__"][0], status.HTTP_429_TOO_MANY_REQUESTS)
        return form_hatasi(form)
    token, _ = Token.objects.get_or_create(user=form.kullanici)
    return Response({"token": token.key, "uye": cikti.uye_ciktisi(form.kullanici, adresler=True)})


@api_view(["POST"])
@permission_classes([AllowAny])
def kayit(request):
    """
    Web'deki kayıt formunun aynısı (telefon biçimi, şifre kuralları, mükerrer numara).
    Şifre bir kez gelir: "tekrar yazın" kutusunu uygulama kendi içinde denetler.
    KVKK aydınlatması ve kullanım koşulları iki ayrı onay; ikisi de zorunlu.
    """
    veri = request.data
    if giris_siniri.kayit_denemesi(request, veri.get("telefon", "")):
        return hata(giris_siniri.GENEL_SINIR_METNI, status.HTTP_429_TOO_MANY_REQUESTS)
    sifre = veri.get("sifre", "")
    form = KayitFormu(data={
        "telefon": veri.get("telefon", ""),
        "ad_soyad": veri.get("ad_soyad", ""),
        "sifre1": sifre, "sifre2": sifre,
        "eposta": veri.get("eposta", ""),
        "kvkk": evet_mi(veri.get("kvkk_onayi")),
        "kosullar": evet_mi(veri.get("kosullar_onayi")),
        "duyuru_izni": evet_mi(veri.get("duyuru_izni")),
    })
    if not form.is_valid():
        giris_siniri.kayit_basarisiz(request)
        return form_hatasi(form, {"sifre1": "sifre", "sifre2": "sifre",
                                  "kvkk": "kvkk_onayi", "kosullar": "kosullar_onayi"})
    kullanici = form.kaydet()
    token, _ = Token.objects.get_or_create(user=kullanici)
    return Response({"token": token.key, "uye": cikti.uye_ciktisi(kullanici, adresler=True)},
                    status=status.HTTP_201_CREATED)


@api_view(["POST"])
def cikis(request):
    """Token silinir; telefon kaybolursa da bu yolla kapatılır."""
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET", "PATCH"])
def ben(request):
    """GET: üye ve adresleri. PATCH: ad soyad / e-posta düzeltme (Hesabım → Bilgilerim)."""
    if request.method == "PATCH":
        kaydedildi, form = bilgileri_guncelle(request.user, dict(request.data))
        if not kaydedildi:
            return form_hatasi(form)
        request.user.refresh_from_db()
    return Response(cikti.uye_ciktisi(request.user, adresler=True))


@api_view(["POST"])
def sifre_degistir(request):
    """
    Web'deki "Şifre değiştir" formunun aynısı (Django'nun şifre kuralları).

    Eski token silinir, yenisi cevapta döner (12.12, SUNUCU onayı): şifre çalındı diye
    değiştiren üyenin hesabı, başka cihazdaki eski oturumla açık kalmasın. Uygulama yeni
    token'ı kaydeder, değiştirdiği telefonda oturum sürer. Web'de de Django öteki
    oturumları aynı anda kapatıyor (update_session_auth_hash).
    Eski şifre hesap başına 15 dakikada 5 kez denenebilir.
    """
    if giris_siniri.sifre_denemesi(request.user):
        return hata(giris_siniri.SIFRE_SINIR_METNI, status.HTTP_429_TOO_MANY_REQUESTS)
    yeni = request.data.get("yeni_sifre", "")
    form = PasswordChangeForm(request.user, data={
        "old_password": request.data.get("eski_sifre", ""),
        "new_password1": yeni, "new_password2": yeni})
    gecerli = form.is_valid()
    if "old_password" not in form.errors:
        giris_siniri.sifre_dogru(request.user)
    if not gecerli:
        return form_hatasi(form, {"old_password": "eski_sifre", "new_password1": "yeni_sifre",
                                  "new_password2": "yeni_sifre"})
    with transaction.atomic():
        form.save()
        Token.objects.filter(user=request.user).delete()
        token = Token.objects.create(user=request.user)
    return Response({"mesaj": "Şifreniz değiştirildi.", "token": token.key})


@api_view(["POST"])
def hesap_sil(request):
    """
    Hesabımı sil (Play ve App Store şartı). Kural hesaplar/islemler.hesap_kapat'ta;
    web'deki /hesap-silme/ sayfası da onu çağırıyor. Şifre ister; açık siparişte kapatmaz.
    """
    kapatildi, mesaj = hesap_kapat(request.user, request.data.get("sifre", ""))
    if not kapatildi:
        if mesaj == giris_siniri.SIFRE_SINIR_METNI:
            return hata(mesaj, status.HTTP_429_TOO_MANY_REQUESTS)
        return hata(mesaj)
    return Response({"mesaj": mesaj})


# -- adresler (kural hesaplar/islemler.py'de; web'in Adreslerim sayfası da oradan) --
ADRES_ALANLARI = ("baslik", "il", "ilce", "mahalle", "acik_adres", "bina_no", "kat",
                  "daire", "tarif")


def _adres_verisi(request):
    return {a: "" if request.data.get(a) is None else str(request.data.get(a))
            for a in ADRES_ALANLARI}


def _adres_cevabi(adres, kod=status.HTTP_200_OK):
    yerel, mesaj = adres_sonuc_metni(adres)
    return Response({"adres": cikti.adres_ciktisi(adres), "mesaj": mesaj}, status=kod)


@api_view(["GET", "POST"])
def adresler(request):
    if request.method == "GET":
        return Response({"adresler": cikti.uye_ciktisi(request.user, adresler=True)["adresler"]})
    adres, form = adres_kaydet(request.user, _adres_verisi(request))
    if adres is None:
        return form_hatasi(form)
    return _adres_cevabi(adres, status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
def adres(request, pk):
    kayit = get_object_or_404(Adres, pk=pk, uye=request.user, aktif=True)
    if request.method == "DELETE":
        adres_kapat(kayit)
        return Response(status=status.HTTP_204_NO_CONTENT)
    # Gönderilmeyen alan kayıttakiyle doldurulur (form hepsini istiyor).
    veri = {"baslik": kayit.baslik, "il": kayit.mahalle.ilce.il_id, "ilce": kayit.mahalle.ilce_id,
            "mahalle": kayit.mahalle_id, "acik_adres": kayit.acik_adres, "bina_no": kayit.bina_no,
            "kat": kayit.kat, "daire": kayit.daire, "tarif": kayit.tarif}
    veri.update({a: str(request.data[a]) for a in ADRES_ALANLARI if a in request.data})
    if kayit.teslim_alacak or kayit.teslim_telefonu:
        # Uygulama bu alanları göstermiyor; web'de girilmişse düzenleme silmesin.
        veri.update({"baskasi_alacak": "on", "teslim_alacak": kayit.teslim_alacak,
                     "teslim_telefonu": kayit.teslim_telefonu})
    adres_kaydi, form = adres_kaydet(request.user, veri, kayit)
    if adres_kaydi is None:
        return form_hatasi(form)
    return _adres_cevabi(adres_kaydi)


@api_view(["POST"])
def adres_varsayilan(request, pk):
    kayit = adres_varsayilan_yap(get_object_or_404(Adres, pk=pk, uye=request.user, aktif=True))
    return Response({"adres": cikti.adres_ciktisi(kayit)})


# ==========================================================================
# B.3 — VİTRİN
# ==========================================================================
@api_view(["GET"])
def vitrin(request):
    b = Baglam(request)
    if not b.vitrin_acik:
        return vitrin_kapali()

    kayitlar = list(b.urunler().order_by("urun__kategori__sira", "urun__sira", "urun__ad"))
    sayilar = {}
    for k in kayitlar:
        sayilar[k.urun.kategori_id] = sayilar.get(k.urun.kategori_id, 0) + 1
    kategoriler = [{"ad": k.ad, "slug": k.slug, "urun_sayisi": sayilar[k.pk]}
                   for k in Kategori.objects.filter(aktif=True) if k.pk in sayilar]
    urunler = [cikti.urun_ciktisi(k, request) for k in kayitlar]
    urunler.sort(key=lambda u: not u["stokta"])        # satıştakiler önde, soluklar sonda

    teslimat = None
    if b.kanal == Kanal.YEREL and b.adres is not None:
        sepet = Sepet.objects.filter(uye=b.kullanici, magaza=b.magaza).first()
        takvim = None
        if sepet and sepet.teslim_takvimi_id and sepet.teslim_takvimi.siparis_alinabilir:
            takvim = sepet.teslim_takvimi
        else:
            gunler = siradaki_teslimler(b.adres.hizmet_mahallesi, adet=1)
            takvim = gunler[0] if gunler else None
        teslimat = cikti.teslimat_ciktisi(takvim)

    a = b.ayarlar
    return Response({
        "kanal": b.kanal,
        "magaza": {"ad": b.magaza.ad, "slug": b.magaza.slug},
        "adres_var": b.adres is not None,
        "teslimat": teslimat,
        "esikler": {"minimum_sepet": cikti.para(a.min_sepet_tutari),
                    "teslimat_ucreti": cikti.para(a.teslimat_ucreti),
                    "ucretsiz_teslimat_esigi": cikti.para(a.ucretsiz_teslimat_esigi),
                    "provizyon_tampon_orani": str(a.provizyon_tampon_orani)},
        "deneme_modu": a.test_modunda_mi,
        # Kargo müşterisine teslim günü yerine kargo bilgisi.
        "kargo": KARGO_BILGISI if b.kanal == Kanal.KARGO else None,
        "kategoriler": kategoriler,
        "urunler": urunler,
    })


@api_view(["GET"])
def urun(request, slug):
    b = Baglam(request)
    if not b.vitrin_acik:
        return vitrin_kapali()
    kayit = get_object_or_404(b.urunler(), urun__slug=slug)
    return Response(cikti.urun_ciktisi(kayit, request, ayrintili=True))


# ==========================================================================
# B.4 — SEPET
# ==========================================================================
def _sepet_cevabi(request, b, sepet, kod=status.HTTP_200_OK):
    gunler = teslimati_tazele(sepet, b.kullanici) if sepet else []
    return Response(cikti.sepet_ciktisi(sepet, gunler, request, engel_ust=b.sepet_engeli),
                    status=kod)


@api_view(["GET", "PATCH"])
def sepet(request):
    b = Baglam(request)
    if not b.vitrin_acik:
        return vitrin_kapali()
    if request.method == "GET":
        # Boş sepet kaydı biriktirmeyelim: yoksa açılmıyor, boş cevap dönüyor.
        return _sepet_cevabi(request, b, Sepet.objects.filter(uye=b.kullanici, magaza=b.magaza).first())

    sepet_ = Sepet.objects.get_or_create(uye=b.kullanici, magaza=b.magaza)[0]
    adres_id = request.data.get("adres_id")
    gun_id = request.data.get("teslim_takvimi_id")
    try:
        teslimat_sec(sepet_, b.kullanici,
                     adres_id=sayi_oku(adres_id) if adres_id is not None else None,
                     gun_id=sayi_oku(gun_id) if gun_id is not None else None)
    except ValidationError as e:
        return dogrulama_hatasi(e)
    return _sepet_cevabi(request, b, sepet_)


@api_view(["POST"])
def sepet_kalem_ekle(request):
    b = Baglam(request)
    if not b.vitrin_acik:
        return vitrin_kapali()
    # Vitrinde görünmeyen ürün (kargo müşterisine kargoya uygun olmayan dahil) eklenemez.
    kayit = b.urunler().filter(urun__slug=request.data.get("urun_slug") or "").first()
    if kayit is None:
        return hata("Ürün bulunamadı.", status.HTTP_404_NOT_FOUND)
    miktar = miktar_oku(request.data.get("miktar"))
    if request.data.get("miktar") not in (None, "") and miktar is None:
        return hata("Miktar okunamadı.")
    sepet_ = Sepet.objects.get_or_create(uye=b.kullanici, magaza=b.magaza)[0]
    try:
        sepet_.ekle(kayit, miktar if miktar is not None else kayit.urun.satis_adimi)
    except ValidationError as e:
        return dogrulama_hatasi(e)
    return _sepet_cevabi(request, b, sepet_, status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
def sepet_kalem(request, pk):
    b = Baglam(request)
    if not b.vitrin_acik:
        return vitrin_kapali()
    kalem = get_object_or_404(SepetKalemi, pk=pk, sepet__uye=b.kullanici, sepet__magaza=b.magaza)
    sepet_ = kalem.sepet
    if request.method == "DELETE":
        kalem.delete()
        return _sepet_cevabi(request, b, sepet_)

    miktar = miktar_oku(request.data.get("miktar"))
    if miktar is None:
        return hata("Miktar okunamadı.")
    if miktar <= 0:                     # web'deki gibi: sıfır yazmak satırı siler
        kalem.delete()
        return _sepet_cevabi(request, b, sepet_)
    kalem.miktar = miktar
    try:
        kalem.full_clean()
    except ValidationError as e:
        return dogrulama_hatasi(e)
    kalem.save()
    return _sepet_cevabi(request, b, sepet_)


# ==========================================================================
# B.5 — SİPARİŞ
# ==========================================================================
def _siparisim(request, numara):
    return get_object_or_404(
        Siparis.objects.select_related("teslim_takvimi__hizmet_mahallesi__mahalle")
        .prefetch_related("kalemler", "talepler"),
        numara=numara, uye=request.user)


@api_view(["GET", "POST"])
def siparisler(request):
    if request.method == "GET":
        kayitlar = (request.user.siparisler.select_related("teslim_takvimi")
                    .prefetch_related("kalemler"))
        return Response([cikti.siparis_ozet_ciktisi(s) for s in kayitlar])

    b = Baglam(request)
    if not b.vitrin_acik:
        return vitrin_kapali()
    if b.sepet_engeli:
        return hata(b.sepet_engeli)
    if not b.ayarlar.test_modunda_mi:
        # Web'deki kuralın aynısı: sanal POS bağlanana kadar yalnızca deneme siparişi.
        return hata("Ödeme sistemi henüz açılmadı; sipariş alınamıyor.",
                    status.HTTP_403_FORBIDDEN)
    # Mesafeli satışta yasal şart: iki metin okunup kabul edilmeden sipariş olmaz.
    if not (evet_mi(request.data.get("on_bilgilendirme"))
            and evet_mi(request.data.get("mesafeli_satis"))):
        return hata("Sipariş için Ön Bilgilendirme Formu'nu okuduğunuzu ve Mesafeli Satış "
                    "Sözleşmesi'ni kabul ettiğinizi onaylayın.")
    sepet_ = Sepet.objects.filter(uye=b.kullanici, magaza=b.magaza).first()
    if sepet_ is None:
        return hata("Sepetiniz boş.")
    teslimati_tazele(sepet_, b.kullanici)
    try:
        siparis, _ = siparis_ver(sepet_, b.kullanici)
    except ValidationError as e:
        return dogrulama_hatasi(e)
    except OdemeAlinamadi as e:
        # 402: uygulama "kartınız reddedildi" diye gösterir; ürünler sepette duruyor.
        return hata(e.mesaj, status.HTTP_402_PAYMENT_REQUIRED)
    return Response(cikti.siparis_ciktisi(_siparisim(request, siparis.numara)),
                    status=status.HTTP_201_CREATED)


@api_view(["GET"])
def siparis_detay(request, numara):
    return Response(cikti.siparis_ciktisi(_siparisim(request, numara)))


@api_view(["POST"])
def siparis_iptal(request, numara):
    siparis = _siparisim(request, numara)
    try:
        cozum, uyari = musteri_iptal(siparis, request.user)
    except ValidationError as e:
        return dogrulama_hatasi(e)
    veri = cikti.siparis_ciktisi(_siparisim(request, numara))
    veri["uyari"] = uyari or None
    return Response(veri)


@api_view(["POST"])
def teslim_onayi(request, numara):
    siparis = _siparisim(request, numara)
    try:
        teslimi_onayla(siparis)
    except ValidationError as e:
        return dogrulama_hatasi(e)
    return Response(cikti.siparis_ciktisi(_siparisim(request, numara)))


@api_view(["POST"])
def talep(request, numara):
    """
    "Bir sorun var". Fotoğraf bu uçtan gelmiyor (şimdilik yalnızca metin);
    fotoğraflı talep web'den açılabiliyor.
    """
    siparis = _siparisim(request, numara)
    sebep = request.data.get("sebep") or Talep.Tur.KUSURLU
    if sebep not in Talep.Tur.values:
        return hata("Sorun türü tanınmadı.", alanlar={"sebep": list(Talep.Tur.values)})
    kalem = None
    kalem_id = request.data.get("kalem_id")
    if kalem_id not in (None, ""):
        kalem = siparis.kalemler.filter(pk=sayi_oku(kalem_id)).first()
        if kalem is None:
            return hata("Bu ürün bu siparişte yok.")
    try:
        kayit = talep_ac(siparis, request.user, sebep, request.data.get("aciklama", ""),
                         kalem=kalem)
    except ValidationError as e:
        return dogrulama_hatasi(e)
    return Response(cikti.talep_ciktisi(kayit), status=status.HTTP_201_CREATED)


# ==========================================================================
# B.6 — KURYE
# ==========================================================================
class KuryeIzni(BasePermission):
    """Kurye ve mağaza yöneticisi; mağazaya bağlı olmalı. Üye 403 alır."""
    message = "Bu ekran yalnızca kurye ve mağaza yöneticisi içindir."

    def has_permission(self, request, view):
        k = request.user
        return bool(k and k.is_authenticated and k.rol in KURYE_ROLLERI and k.magaza_id)


def _rota(request, takvim_id):
    # Başka mağazanın ya da başka kuryeye atanmış rota 404: var olduğu bile söylenmesin.
    return get_object_or_404(
        gorulebilen_rotalar(request.user, request.user.magaza)
        .select_related("hizmet_mahallesi__mahalle", "hizmet_mahallesi__magaza", "kurye"),
        pk=takvim_id)


def _kurye_siparisi(request, numara):
    return get_object_or_404(
        Siparis.objects.prefetch_related("kalemler"), numara=numara,
        magaza=request.user.magaza,
        teslim_takvimi__in=gorulebilen_rotalar(request.user, request.user.magaza))


@api_view(["GET"])
@permission_classes([IsAuthenticated, KuryeIzni])
def kurye_bugun(request):
    return Response({
        "tarih": timezone.localdate().isoformat(),
        "rotalar": [cikti.rota_ozet_ciktisi(t)
                    for t in bugunun_rotalari(request.user, request.user.magaza)],
        # Teslim günü geçmiş, elde kalan paketler. Boşsa uygulama başlığı göstermez.
        "dunden_kalanlar": [cikti.durak_ciktisi(s) for s in
                            dunden_kalanlar(request.user, request.user.magaza)
                            .prefetch_related("kalemler", "paketler")],
        # "Ulaşılamadı" derken seçilecek dört sebep (anahtar → metin).
        "ulasilamadi_sebepleri": [{"anahtar": k, "ad": v} for k, v in ULASILAMADI_SEBEPLERI.items()],
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated, KuryeIzni])
def kurye_rota(request, takvim_id):
    takvim = _rota(request, takvim_id)
    siparisler = list(rota_siparisleri(takvim).prefetch_related("kalemler"))
    sirali, kaynak = duraklari_sirala(siparisler, takvim.hizmet_mahallesi.magaza)
    return Response({
        **cikti.rota_ozet_ciktisi(takvim),
        "sira_kaynagi": kaynak,
        "yola_cikacak": sum(1 for s in siparisler if s.durum == Siparis.Durum.HAZIRLANIYOR),
        "duraklar": [cikti.durak_ciktisi(s) for s in sirali],
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated, KuryeIzni])
def kurye_yola_cik(request, takvim_id):
    takvim = _rota(request, takvim_id)
    return Response({"yola_cikan": len(yola_cikar(takvim))})


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated, KuryeIzni])
def kurye_teslim(request, numara):
    """GET: tek durak (uygulamanın teslim ekranı). POST: teslim ettim (isteğe bağlı teslim_kodu)."""
    siparis = _kurye_siparisi(request, numara)
    if request.method == "GET":
        veri = cikti.durak_ciktisi(siparis)
        veri["teslim_edilebilir"] = siparis.durum in TESLIM_EDILECEK
        return Response(veri)
    try:
        teslim_kaydet(siparis, teslim_kodu=request.data.get("teslim_kodu"))
    except ValidationError as e:
        return dogrulama_hatasi(e)
    veri = cikti.durak_ciktisi(siparis)
    veri["kodla_onaylandi"] = siparis.kodla_onaylandi
    return Response(veri)


@api_view(["POST"])
@permission_classes([IsAuthenticated, KuryeIzni])
def kurye_ulasilamadi(request, numara):
    siparis = _kurye_siparisi(request, numara)
    try:
        ulasilamadi_yaz(siparis, request.user, request.data.get("sebep", ""))
    except ValidationError as e:
        return dogrulama_hatasi(e)
    return Response(cikti.durak_ciktisi(siparis))


# ==========================================================================
# B.7 — HİZMET ALANI VE KARGO
# ==========================================================================
# Kargo satışı henüz açılmadı: ücret, ücretsiz kargo eşiği ve tahmini gün belirlenmedi.
# Sayı uydurmuyoruz; değerler belirlenince SatisAyarlari'na alan olarak girecek.
KARGO_BILGISI = {
    "acik": False,
    "ucret": None,
    "ucretsiz_esik": None,
    "tahmini_gun": None,
    "not": "Kargoyla satış henüz açılmadı.",
}


@api_view(["GET"])
@permission_classes([AllowAny])
def hizmet_alani(request):
    """
    Uygulama ilk açılışta soruyor: bu mahalleye kurye geliyor mu, yoksa kargo mu?
    Girişsiz. `il` ve `ilce` verilirse mahallenin onlara ait olduğu denetlenir.
    """
    mahalle_id = sayi_oku(request.query_params.get("mahalle"))
    if mahalle_id is None:
        return hata("Mahalle seçin.", alanlar={"mahalle": ["Zorunlu."]})
    mahalle = Mahalle.objects.select_related("ilce__il").filter(pk=mahalle_id).first()
    if mahalle is None:
        return hata("Mahalle bulunamadı.", status.HTTP_404_NOT_FOUND)
    il, ilce = sayi_oku(request.query_params.get("il")), sayi_oku(request.query_params.get("ilce"))
    if (ilce is not None and mahalle.ilce_id != ilce) or (il is not None and mahalle.ilce.il_id != il):
        return hata("Mahalle seçilen il ya da ilçede değil.")

    hizmet = mahalle.yerel_hizmet()
    yerel = hizmet is not None and hizmet.magaza.aktif
    siradaki = siradaki_teslimler(hizmet, adet=1) if yerel else []
    return Response({
        "kanal": Kanal.YEREL if yerel else Kanal.KARGO,
        "yerel_teslimat": yerel,
        "mahalle": {"id": mahalle.pk, "ad": mahalle.ad, "ilce": mahalle.ilce.ad,
                    "il": mahalle.ilce.il.ad},
        "magaza": {"ad": hizmet.magaza.ad, "slug": hizmet.magaza.slug} if yerel else None,
        "teslim_gunleri": hizmet.teslim_gunleri_metni() if yerel else None,
        "siradaki_teslimat": cikti.teslimat_ciktisi(siradaki[0]) if siradaki else None,
        "kargo": None if yerel else KARGO_BILGISI,
    })


# ==========================================================================
# Kayıt ve mahalle talebi için coğrafya (girişsiz)
# ==========================================================================
@api_view(["GET"])
@permission_classes([AllowAny])
def cografya(request):
    """
    Uygulamadaki il → ilçe → mahalle seçimi. Tek uç, adım adım:
    `?` → iller · `?il=` → o ilin ilçeleri · `?ilce=` → o ilçenin mahalleleri.
    Yalnızca ilçesi yüklü iller listelenir (web'deki mahalle talebi formuyla aynı kural).
    Mahallesi yüklü olmayan ilçede liste boş döner; uygulama adı yazdırır.
    """
    il, ilce = sayi_oku(request.query_params.get("il")), sayi_oku(request.query_params.get("ilce"))
    if ilce is not None:
        kayitlar = Mahalle.objects.filter(ilce_id=ilce).order_by("ad")
        return Response({"mahalleler": [{"id": m.pk, "ad": m.ad} for m in kayitlar]})
    if il is not None:
        kayitlar = Ilce.objects.filter(il_id=il).order_by("ad")
        return Response({"ilceler": [{"id": i.pk, "ad": i.ad} for i in kayitlar]})
    kayitlar = Il.objects.filter(ilceler__isnull=False).distinct().order_by("ad")
    return Response({"iller": [{"id": i.pk, "ad": i.ad} for i in kayitlar]})


@api_view(["POST"])
@permission_classes([AllowAny])
def mahalle_talebi(request):
    """
    "Mahallemize de gelin". Web'deki formun aynısı (MahallemeGelinFormu): aydınlatma
    onayı zorunlu, mahalle listesi yüklü ilçede seçim, değilse ad. Kural
    hesaplar/islemler.py'de; giriş yapmış üyenin talebi üyeye bağlanır.
    """
    veri = request.data
    if giris_siniri.talep_denemesi(request):
        return hata(giris_siniri.GENEL_SINIR_METNI, status.HTTP_429_TOO_MANY_REQUESTS)
    form = MahallemeGelinFormu(data={
        "il": veri.get("il", ""), "ilce": veri.get("ilce", ""),
        "mahalle": veri.get("mahalle", "") or "", "mahalle_adi": veri.get("mahalle_adi", ""),
        "ad_soyad": veri.get("ad_soyad", ""), "telefon": veri.get("telefon", ""),
        "eposta": veri.get("eposta", ""), "kvkk": evet_mi(veri.get("kvkk_onayi")),
    })
    if not form.is_valid():
        giris_siniri.talep_geri_al(request)
        return form_hatasi(form, {"kvkk": "kvkk_onayi"})
    # Girişsiz istekte request.user None (DRF ayarı: UNAUTHENTICATED_USER yok).
    uye = request.user if getattr(request.user, "is_authenticated", False) else None
    sonuc, mesaj = mahalle_talebi_kaydet(form.cleaned_data, uye=uye, kaynak="mobil uygulama")
    return Response({"sonuc": sonuc, "mesaj": mesaj},
                    status=status.HTTP_201_CREATED if sonuc == "alindi" else status.HTTP_200_OK)
