"""
Web ile mobil uygulamanın ortak kullandığı hesap işlemleri.

Kural burada bir kez yazılır; web görünümü de API de bunu çağırır, ikisi ayrışmasın.
"""

from core.models import IlgiKaydi

# Sonucun türü: uygulama ekranı buna göre renk seçer, cümleyi olduğu gibi gösterir.
ZATEN_GELIYORUZ = "zaten_geliyoruz"
ZATEN_VAR = "zaten_var"
ALINDI = "alindi"


def mahalle_talebi_kaydet(veri, uye=None, kaynak="mahalleme gelin sayfası"):
    """
    "Mahallemde de Bostanhane olsun" talebi. `veri`: MahallemeGelinFormu.cleaned_data.

    Talep haritası mahalle mahalle sayıyor; şube kararı bu sayıdan çıkacak. Bu yüzden
    aynı kişi aynı mahalleyi iki kez gönderirse yeni kayıt açılmaz, zaten gittiğimiz
    mahalle için de hiç açılmaz — sayı şişmesin.

    Döner: (sonuç türü, müşteriye gösterilecek cümle).
    """
    mahalle, ilce = veri["mahalle"], veri["ilce"]
    if mahalle and mahalle.yerel_hizmet():
        return ZATEN_GELIYORUZ, (f"Bu mahalleye zaten geliyoruz! {mahalle.ad} için teslim "
                                 "gününü adresinizi ekleyince görürsünüz.")
    ayni = IlgiKaydi.objects.filter(telefon=veri["telefon"])
    ayni = (ayni.filter(mahalle=mahalle) if mahalle
            else ayni.filter(ilce=ilce, mahalle_adi__iexact=veri["mahalle_adi"]))
    yer = mahalle.ad if mahalle else veri["mahalle_adi"]
    if ayni.exists():
        return ZATEN_VAR, (f"Teşekkürler, {yer} için talebiniz zaten bizde. "
                           "Mahallenize geldiğimizde ilk size haber vereceğiz.")
    IlgiKaydi.objects.create(
        ad_soyad=veri["ad_soyad"], telefon=veri["telefon"], eposta=veri["eposta"],
        uye=uye, ilce=ilce, mahalle=mahalle, mahalle_adi=veri["mahalle_adi"], kaynak=kaynak)
    return ALINDI, (f"Teşekkürler, {yer} için talebinizi aldık. "
                    "Mahallenize geldiğimizde ilk size haber vereceğiz.")


# -- adresler ------------------------------------------------------------------
# Web'deki "Adreslerim" sayfası da uygulamanın adres uçları da buradan geçer:
# kural (il → ilçe → mahalle tutarlılığı, başlık tekilliği, ilk adres varsayılan,
# silinen adres kapatılır) tek yerde.

def adres_kaydet(uye, veri, adres=None):
    """
    Yeni adres açar ya da `adres`i günceller. `veri`: il, ilce, mahalle (numara),
    baslik, acik_adres, bina_no, kat, daire, tarif (+ isteğe bağlı baskasi_alacak,
    teslim_alacak, teslim_telefonu).

    Döner: (adres ya da None, form). Kaydedilemediyse hatalar `form.errors`ta.
    """
    from .forms import AdresFormu

    form = AdresFormu(veri, instance=adres, uye=uye)
    if not form.is_valid():
        return None, form
    return form.save(), form


def adres_sonuc_metni(adres):
    """Kayıttan sonra gösterilecek cümle: (yerel_mi, cümle)."""
    if adres.yerel_teslimat_var:
        return True, (f"Adres kaydedildi. {adres.mahalle.ad} Mahallesi teslim günü: "
                      f"{adres.hizmet_mahallesi.teslim_gunleri_metni()}.")
    return False, ("Adres kaydedildi. Bu mahalleye kurye gitmiyor; kargo ile gönderim "
                   "açıldığında bu adresi kullanabilirsiniz.")


def adres_varsayilan_yap(adres):
    adres.varsayilan = True
    adres.save()          # öteki adreslerin varsayılanlığını model kapatır
    return adres


def adres_kapat(adres):
    """
    Adres silinmez, kapatılır: geçmiş siparişler adresin kopyasını taşıyor ama
    sepet ve raporlar kayda bağlı kalabilir. Başlık serbest kalsın diye yeniden
    adlandırılır (üye + başlık veritabanında tekil). Varsayılansa sıradaki geçer.
    """
    uye = adres.uye
    varsayilandi = adres.varsayilan
    adres.aktif = False
    adres.varsayilan = False
    adres.baslik = f"{adres.baslik[:24]} · silindi {adres.pk}"
    adres.save()
    if varsayilandi:
        sonraki = uye.adresler.filter(aktif=True).first()
        if sonraki:
            adres_varsayilan_yap(sonraki)


# -- bilgilerim ----------------------------------------------------------------
def bilgileri_guncelle(kullanici, veri):
    """
    Ad soyad, e-posta (ve kampanya izni) düzeltme. Web'deki Hesabım formu ile uygulamanın
    `PATCH /ben/` ucu bunu çağırır. Gönderilmeyen alan kayıttaki değerle kalır.

    Döner: (kaydedildi_mi, form).
    """
    from .forms import HesapFormu

    tam = {"ad_soyad": kullanici.ad_soyad, "eposta": kullanici.eposta,
           "duyuru_izni": "on" if kullanici.duyuru_izni else ""}
    tam.update({k: v for k, v in veri.items() if k in tam})
    if "duyuru_izni" in veri:
        tam["duyuru_izni"] = "on" if veri["duyuru_izni"] in (True, "on", "true", "1", 1) else ""
    form = HesapFormu(tam, instance=kullanici)
    if not form.is_valid():
        return False, form
    form.save()
    return True, form
