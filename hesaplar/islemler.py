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
