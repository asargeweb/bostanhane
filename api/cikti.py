"""
Modelleri uygulamanın okuyacağı sözlüklere çeviren işlevler.

DRF serileştiricileri yerine düz işlevler: alanların çoğu hesaplanan değer (tazelik
metni, sepet toplamı, durum çizgisi) ve hepsi modeldeki özelliklerden geliyor;
serileştirici sınıfı burada yalnızca araya bir katman daha koyardı.

Para ve miktar **metin** olarak gider ("32.90", "0.500"): JSON sayısı ondalıkta
yuvarlama hatası yapar, telefonda 32.9 ile 32.90 arasında fark çıkmasın.
"""

from django.utils import timezone

from katalog.views import kart_bilgisi
from odeme.models import siparis_ozeti
from siparis.teslim_onayi import onay_bekliyor_mu, otomatik_onaylandi_mi
from talep.models import Talep

from .metinler import durum_adimlari, tazelik_metni


def para(tutar):
    return None if tutar is None else f"{tutar:.2f}"


def miktar(sayi):
    return None if sayi is None else f"{sayi:.3f}"


def gorsel_adresi(alan, request=None):
    if not alan:
        return None
    adres = alan.url
    return request.build_absolute_uri(adres) if request and adres.startswith("/") else adres


# -- hesap --------------------------------------------------------------------
def adres_ciktisi(adres):
    return {
        "id": adres.pk,
        "baslik": adres.baslik,
        "mahalle": {"id": adres.mahalle_id, "ad": adres.mahalle.ad},
        "ilce": adres.mahalle.ilce.ad,
        "il": adres.mahalle.ilce.il.ad,
        # Düzenleme ekranı seçiciyi bunlarla doldurur.
        "ilce_id": adres.mahalle.ilce_id,
        "il_id": adres.mahalle.ilce.il_id,
        "acik_adres": adres.acik_adres,
        "bina_no": adres.bina_no, "kat": adres.kat, "daire": adres.daire,
        "tarif": adres.tarif,
        "varsayilan": adres.varsayilan,
        "yerel_teslimat_var": adres.yerel_teslimat_var,
        "teslim_gunleri": (adres.hizmet_mahallesi.teslim_gunleri_metni()
                           if adres.yerel_teslimat_var else ""),
    }


def uye_ciktisi(kullanici, adresler=False):
    veri = {
        "id": kullanici.pk,
        "telefon": kullanici.telefon,
        "ad_soyad": kullanici.ad_soyad,
        "eposta": kullanici.eposta,
        "rol": kullanici.rol,
        "duyuru_izni": kullanici.duyuru_izni,
        # "Aralık 2026'dan beri üye" için.
        "uye_tarihi": timezone.localtime(kullanici.olusturuldu).date().isoformat(),
    }
    if adresler:
        veri["adresler"] = [adres_ciktisi(a) for a in
                            kullanici.adresler.filter(aktif=True)
                            .select_related("mahalle__ilce__il")]
    return veri


# Kod teslim edilene kadar gösterilir; teslimden ya da iptalden sonra işe yaramaz.
KODLU_DURUMLAR = {"alindi", "kesildi", "hazirlaniyor", "yolda"}

GUN_ADLARI = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


# -- vitrin -------------------------------------------------------------------
def urun_ciktisi(kayit, request=None, ayrintili=False):
    """Bir mağaza ürünü (fiyat ve durum mağazaya göre)."""
    urun = kayit.urun
    kart = kart_bilgisi(kayit)
    veri = {
        "slug": urun.slug,
        "ad": urun.ad,
        "fiyat": para(kayit.fiyat),
        "birim": urun.birim.ad,
        "birim_kisa": urun.birim.kisaltma,
        "tartili_mi": urun.tartili_mi,
        "satis_adimi": miktar(urun.satis_adimi),
        "baslangic_miktari": miktar(kart["baslangic"]),
        "ambalaj_bilgisi": urun.ambalaj_bilgisi,
        "taze_mi": urun.taze_mi,
        "tazelik_metni": tazelik_metni(urun),
        "kargoya_uygun": urun.kargo_satis,
        "stokta": kart["satista"],
        # "Tükendi" / "Mevsim dışı" — stokta olmayan ürün listeden düşmüyor, soluk görünüyor.
        "etiket": kart["etiket"],
        "gorsel": gorsel_adresi(urun.gorsel, request),
        "kategori": {"ad": urun.kategori.ad, "slug": urun.kategori.slug},
    }
    if ayrintili:
        veri.update({
            "aciklama": urun.aciklama,
            "uyari_metni": urun.uyari_metni,
            "mevsim": urun.mevsim,
            "durum_notu": kart["not_metni"],
        })
    return veri


def teslimat_ciktisi(takvim):
    if takvim is None:
        return None
    kalan = takvim.kesime_kalan
    return {
        "takvim_id": takvim.pk,
        "mahalle": takvim.hizmet_mahallesi.mahalle.ad,
        "tarih": takvim.tarih.isoformat(),
        "gun_adi": GUN_ADLARI[takvim.tarih.weekday()],
        "kesim_zamani": timezone.localtime(takvim.kesim_zamani).isoformat(),
        # Uygulama geri sayımı kendi saatiyle değil bu sayıyla kursun: telefonun
        # saati yanlış olabilir, sunucununki doğru.
        "kalan_saniye": int(kalan.total_seconds()) if kalan else 0,
    }


# -- sepet --------------------------------------------------------------------
def sepet_ciktisi(sepet, gunler, request=None, engel_ust=None):
    """
    `engel_ust`: sepetin kendi kurallarından önce gelen engel (ör. kargo siparişi
    henüz açık değil). Verilirse `siparise_hazir` false olur.
    """
    if sepet is None:
        return {"kalemler": [], "ara_toplam": "0.00", "teslimat_ucreti": "0.00",
                "toplam": "0.00", "provizyon_tutari": "0.00", "tartili_var": False,
                "eksik_tutar": None, "ucretsize_kalan": None,
                "adres": None, "teslimat": None, "secilebilir_gunler": [],
                "siparise_hazir": False, "engel": engel_ust or "Sepetiniz boş."}
    kalemler = sepet.kalemler.select_related("magaza_urun__urun__birim",
                                             "magaza_urun__urun__kategori")
    hazir, engel = sepet.siparise_hazir_mi()
    if engel_ust:
        hazir, engel = False, engel_ust
    return {
        "kalemler": [{
            "id": k.pk,
            "urun": {"slug": k.urun.slug, "ad": k.urun.ad, "birim_kisa": k.urun.birim.kisaltma,
                     "tartili_mi": k.urun.tartili_mi, "satis_adimi": miktar(k.urun.satis_adimi),
                     "gorsel": gorsel_adresi(k.urun.gorsel, request)},
            "miktar": miktar(k.miktar),
            "miktar_metni": k.miktar_metni,
            "birim_fiyat": para(k.magaza_urun.fiyat),
            "tutar": para(k.tutar),
            "provizyon_tutari": para(k.provizyon_tutari),
            "uygun": k.uygun_mu()[0],
        } for k in kalemler],
        "ara_toplam": para(sepet.ara_toplam),
        "teslimat_ucreti": para(sepet.teslimat_ucreti),
        "toplam": para(sepet.toplam),
        # Karttan bloke edilecek tutar: tartılı üründe tahmini tutar + tampon.
        "provizyon_tutari": para(sepet.provizyon_toplami),
        "tartili_var": sepet.tartili_var_mi,
        "eksik_tutar": para(sepet.eksik_tutar),
        "ucretsize_kalan": para(sepet.ucretsize_kalan),
        "adres": adres_ciktisi(sepet.adres) if sepet.adres_id else None,
        "teslimat": teslimat_ciktisi(sepet.teslim_takvimi) if sepet.teslim_takvimi_id else None,
        "secilebilir_gunler": [teslimat_ciktisi(g) for g in gunler],
        "siparise_hazir": hazir,
        "engel": engel or None,
    }


# -- sipariş ------------------------------------------------------------------
def siparis_ozet_ciktisi(siparis):
    return {
        "numara": siparis.numara,
        "durum": siparis.durum,
        "durum_metni": siparis.get_durum_display(),
        "kanal": siparis.kanal,
        "olusturuldu": siparis.olusturuldu,
        "teslim_tarihi": (siparis.teslim_takvimi.tarih.isoformat()
                          if siparis.teslim_takvimi_id else None),
        "toplam": para(siparis.toplam),
        "kalem_sayisi": siparis.kalemler.count(),
        "deneme": siparis.test_siparisi,
    }


def kalem_ciktisi(kalem):
    return {
        "id": kalem.pk,
        "urun_adi": kalem.urun_adi,
        "birim": kalem.birim_adi,
        "tartili_mi": kalem.tartili_mi,
        "birim_fiyat": para(kalem.birim_fiyat),
        "siparis_miktari": miktar(kalem.siparis_miktari),
        "teslim_miktari": miktar(kalem.teslim_miktari),
        "tutar": para(kalem.tutar),
        "bulunamadi": kalem.bulunamadi_mi,
        "eksik": kalem.eksik_mi,
        # Müşteriden düşülen tutar (pozitif). Tasarımdaki üstü çizili satır.
        "dusulen_tutar": para(-kalem.fark_tutari) if kalem.eksik_mi else None,
    }


def paket_ciktisi(siparis):
    """Mühürlü paketler: kurye ve müşteri kapıda "mühür sağlam mı" diye bakar."""
    return [{"muhur_no": p.muhur_no} for p in siparis.paketler.all()]


def talep_ciktisi(talep):
    return {
        "id": talep.pk,
        "kalem_id": talep.kalem_id,
        "sebep": talep.tur,
        "sebep_metni": talep.get_tur_display(),
        "aciklama": talep.aciklama,
        "durum": talep.durum,
        "durum_metni": talep.get_durum_display(),
        "olusturuldu": talep.olusturuldu,
    }


def siparis_ciktisi(siparis):
    ozet = siparis_ozeti(siparis)
    acilabilir, talep_engeli = Talep.acilabilir_mi(siparis)
    veri = siparis_ozet_ciktisi(siparis)
    veri.update({
        "odeme_durumu": siparis.odeme_durumu,
        "odeme_durumu_metni": siparis.get_odeme_durumu_display(),
        "teslimat": {
            "ad_soyad": siparis.teslim_ad_soyad,
            "telefon": siparis.teslim_telefon,
            "acik_adres": siparis.teslim_acik_adres,
            "mahalle": siparis.teslim_mahalle,
            "ilce": siparis.teslim_ilce,
            "il": siparis.teslim_il,
            "tarif": siparis.teslim_tarif,
            "takvim": teslimat_ciktisi(siparis.teslim_takvimi) if siparis.teslim_takvimi_id else None,
        },
        "ara_toplam": para(siparis.ara_toplam),
        "teslimat_ucreti": para(siparis.teslimat_ucreti),
        "provizyon_tutari": para(siparis.provizyon_tutari),
        "odeme": {"bloke": para(ozet["bloke"]), "cekilen": para(ozet["cekilen"]),
                  "iade": para(ozet["iade"]), "acik_bloke": para(ozet["acik_bloke"]),
                  "cozulen_fark": para(ozet["cozulen_fark"])},
        "kalemler": [kalem_ciktisi(k) for k in siparis.kalemler.all()],
        "adimlar": durum_adimlari(siparis),
        "iptal_edilebilir": siparis.degistirilebilir_mi,
        "onay_bekliyor": onay_bekliyor_mu(siparis),
        "otomatik_onaylandi": otomatik_onaylandi_mi(siparis),
        "talep_acilabilir": acilabilir,
        "talep_engeli": talep_engeli or None,
        "talepler": [talep_ciktisi(t) for t in siparis.talepler.all()],
        # Yalnızca müşterinin kendi detayında: kurye çıktısında bilerek yok, yoksa
        # kurye kodu kendisi okutup teslimi kesinleştirebilirdi.
        "teslim_kodu": siparis.teslim_kodu if siparis.durum in KODLU_DURUMLAR else None,
        "kodla_onaylandi": siparis.kodla_onaylandi,
        "paketler": paket_ciktisi(siparis),
    })
    return veri


# -- kurye ----------------------------------------------------------------------
def rota_ozet_ciktisi(takvim):
    return {
        "takvim_id": takvim.pk,
        "mahalle": takvim.hizmet_mahallesi.mahalle.ad,
        "tarih": takvim.tarih.isoformat(),
        "sira": takvim.hizmet_mahallesi.sira,
        "kurye": takvim.kurye.ad_soyad if takvim.kurye_id else None,
        "bekleyen": getattr(takvim, "bekleyen", None),
        "teslim_edilen": getattr(takvim, "teslim", None),
        "toplanmadi": getattr(takvim, "toplanmadi", None),
    }


def durak_ciktisi(siparis):
    """Kuryenin kapıda ihtiyaç duyduğu her şey. Tutar yalnızca müşteri sorarsa diye."""
    from lojistik.islemler import harita_sorgusu, ulasilamadi_mi
    return {
        "numara": siparis.numara,
        "durum": siparis.durum,
        "durum_metni": siparis.get_durum_display(),
        "ad_soyad": siparis.teslim_ad_soyad,
        "telefon": siparis.teslim_telefon,
        "acik_adres": siparis.teslim_acik_adres,
        "mahalle": siparis.teslim_mahalle,
        "tarif": siparis.teslim_tarif,
        "ilce": siparis.teslim_ilce,
        # Navigasyon düğmesi bunu telefonun haritasına verir (web kurye ekranıyla aynı kural).
        "harita": harita_sorgusu(siparis),
        "enlem": None if siparis.teslim_enlem is None else str(siparis.teslim_enlem),
        "boylam": None if siparis.teslim_boylam is None else str(siparis.teslim_boylam),
        "paket_sayisi": getattr(siparis, "paket", None),
        "tutar": para(siparis.toplam),
        "ulasilamadi": ulasilamadi_mi(siparis),
        # 1 → "2. deneme" (rotanın sonunda); 2 → teslim edilemedi, rotadan düştü.
        "ulasilamadi_sayisi": siparis.ulasilamadi_sayisi,
        "teslim_tarihi": (siparis.teslim_takvimi.tarih.isoformat()
                          if siparis.teslim_takvimi_id else None),
        # Kuryenin müşteriye söyleyeceği: "domates bulunamadı, parası düşüldü".
        "paketler": paket_ciktisi(siparis),
        "eksik_kalemler": [{"urun_adi": k.urun_adi, "birim": k.birim_adi,
                            "siparis_miktari": miktar(k.siparis_miktari),
                            "teslim_miktari": miktar(k.teslim_miktari),
                            "bulunamadi": k.bulunamadi_mi}
                           for k in siparis.eksik_kalemler],
    }
