"""
Kurye ekranları (Adım 6b): bugünün teslimatları, güzergâh sırasıyla rota, teslim kaydı.

Kapıda ödeme yok — kart önceden çekiliyor. Tutar yalnızca müşteri sorarsa
söylensin diye görünür.

Hangi kuryenin hangi rotayı gördüğü `TeslimTakvimi.kuryenin_rotalari`'nda:
atanmış rota yalnızca kuryesine, atanmamış rota mağazanın bütün kuryelerine
görünür. Yola çıkma, teslim ve "ulaşılamadı" adımları `lojistik/islemler.py`'de;
mobil API de aynılarını çağırıyor. Bu dosyada ayrıca kural yazılmıyor.
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from hesaplar.erisim import personel_gerekli
from hesaplar.models import Rol
from siparis.models import Siparis

from .islemler import (TESLIM_EDILECEK, ULASILAMADI, ULASILAMADI_SEBEPLERI, bugunun_rotalari,
                       duraklari_sirala, dunden_kalanlar, rota_siparisleri, teslim_kaydet,
                       ulasilamadi_mi, ulasilamadi_yaz, yola_cikar)
from .islemler import gorulebilen_rotalar as _rotalar

KURYE_ROLLERI = {Rol.KURYE, Rol.MAGAZA_YONETICISI}
kurye_gerekli = personel_gerekli(KURYE_ROLLERI, "Kurye ekranı")


def gorulebilen_rotalar(request):
    """Bu kişinin görebileceği rotalar: kendi mağazası + atama kuralı."""
    return _rotalar(request.user, request.magaza)


@kurye_gerekli
def bugun(request):
    """Bugünün teslimatları, mahalle başına kaç paket — güzergâh sırasıyla."""
    kalanlar = list(dunden_kalanlar(request.user, request.magaza))
    for siparis in kalanlar:
        siparis.ulasilamadi = ulasilamadi_mi(siparis)
    return render(request, "kurye/bugun.html", {
        "takvimler": bugunun_rotalari(request.user, request.magaza),
        "dunden_kalanlar": kalanlar,
        "bugun": timezone.localdate()})


@kurye_gerekli
def rota(request, pk):
    takvim = get_object_or_404(
        gorulebilen_rotalar(request).select_related("hizmet_mahallesi__mahalle",
                                                    "hizmet_mahallesi__magaza", "kurye"), pk=pk)
    # Sıra API ve mobil kurye ekranıyla aynı işlevden: en yakın durak, sonra "2. deneme",
    # en sonda teslim edilenler.
    siparisler, _ = duraklari_sirala(list(rota_siparisleri(takvim)), takvim.hizmet_mahallesi.magaza)
    for siparis in siparisler:
        siparis.ulasilamadi = ulasilamadi_mi(siparis)
    return render(request, "kurye/rota.html", {
        "takvim": takvim,
        "siparisler": siparisler,
        "yola_cikacak": sum(1 for s in siparisler if s.durum == Siparis.Durum.HAZIRLANIYOR),
    })


@kurye_gerekli
@require_POST
def yola_cik(request, pk):
    """Paketlenmiş siparişleri YOLDA yapar — müşteri "Yolda" görsün. Paneldeki işlemle aynı."""
    takvim = get_object_or_404(gorulebilen_rotalar(request), pk=pk)
    adet = len(yola_cikar(takvim))
    messages.success(request, f"{adet} sipariş yola çıktı.")
    return redirect("kurye_rota", pk=pk)


def _kuryenin_siparisi(request, numara):
    """Başka kuryeye atanmış rotanın siparişi açılmaz — adres ve telefon kişisel veri."""
    return get_object_or_404(
        Siparis.objects.select_related("teslim_takvimi__hizmet_mahallesi__mahalle"),
        numara=numara, magaza=request.magaza, teslim_takvimi__in=gorulebilen_rotalar(request))


@kurye_gerekli
def teslim(request, numara):
    siparis = _kuryenin_siparisi(request, numara)
    if siparis.teslim_enlem is not None and siparis.teslim_boylam is not None:
        harita = f"{siparis.teslim_enlem},{siparis.teslim_boylam}"
    else:
        harita = (f"{siparis.teslim_acik_adres}, {siparis.teslim_mahalle} Mahallesi, "
                  f"{siparis.teslim_ilce}, {siparis.teslim_il}")
    notlar = [satir for satir in siparis.ic_not.splitlines() if ULASILAMADI in satir]
    return render(request, "kurye/teslim.html", {
        "siparis": siparis,
        "harita": harita,
        "ulasilamadi_notlari": notlar,
        "teslim_edilebilir": siparis.durum in TESLIM_EDILECEK,
        "eksikler": siparis.eksik_kalemler,
        "sebepler": ULASILAMADI_SEBEPLERI.items(),
    })


@kurye_gerekli
@require_POST
def teslim_et(request, numara):
    siparis = _kuryenin_siparisi(request, numara)
    try:
        teslim_kaydet(siparis)
    except ValidationError as hata:
        messages.error(request, " ".join(hata.messages))
        return redirect("kurye_teslim", numara=numara)
    messages.success(request, f"{siparis.teslim_ad_soyad} — teslim edildi.")
    return redirect("kurye_rota", pk=siparis.teslim_takvimi_id) if siparis.teslim_takvimi_id \
        else redirect("kurye")


@kurye_gerekli
@require_POST
def ulasilamadi(request, numara):
    """Kapıda teslim edilemedi: 1. kez rotanın sonuna, 2. kez kapanır (bkz. islemler)."""
    siparis = _kuryenin_siparisi(request, numara)
    try:
        ulasilamadi_yaz(siparis, request.user, request.POST.get("sebep", ""))
    except ValidationError as hata:
        messages.error(request, " ".join(hata.messages))
        return redirect("kurye_teslim", numara=numara)
    if siparis.durum == Siparis.Durum.TESLIM_EDILEMEDI:
        messages.info(request, f"{siparis.teslim_ad_soyad}: ikinci kez ulaşılamadı. Sipariş "
                               f"kapandı (teslim edilemedi); paketi depoya geri getirin.")
    else:
        messages.info(request, f"{siparis.teslim_ad_soyad}: ulaşılamadı. Sipariş rotanın "
                               f"sonuna alındı, rotayı bitirince bir daha deneyin.")
    return redirect("kurye_rota", pk=siparis.teslim_takvimi_id) if siparis.teslim_takvimi_id \
        else redirect("kurye")
