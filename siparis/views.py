"""
Sepet ekranı.

Ödeme yok (sanal POS seçilmedi). Vitrin TEST modundayken sepet "deneme siparişi"
olarak siparişe çevrilebilir: sipariş akışını, panel ekranlarını ve alım listesini
gerçek veriyle denemek için. AÇIK modda POS gelene kadar sipariş düğmesi kapalı.

Sepet ve sipariş kuralları modelde (`siparise_hazir_mi`, `siparise_cevir`); burada
yalnızca çağrılıyorlar.
"""

from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.araclar import kimlik_oku, para_yaz
from katalog.models import MagazaUrun

from .islemler import OdemeAlinamadi
from .islemler import siparis_ver as siparis_ver_islemi
from .models import SepetKalemi
from .vitrin_araclari import sepet_bul, teslimati_tazele, vitrin_gerekli
from .vitrin_araclari import teslimat_sec as teslimat_secimi


def _miktar(metin):
    try:
        sayi = Decimal(str(metin).replace(",", "."))
    except (InvalidOperation, TypeError):
        return None
    # "NaN", "Infinity", "1e999" Decimal'e girer ama karşılaştırma ve hesapta
    # patlar (500, 12.12 gece turu). Sepet satırına sığmayan değer okunamamış sayılır.
    return sayi if sayi.is_finite() and abs(sayi) < 1000000 else None


def _geri(request, varsayilan="sepet"):
    hedef = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if hedef and url_has_allowed_host_and_scheme(hedef, {request.get_host()},
                                                 require_https=request.is_secure()):
        return hedef
    return varsayilan


@vitrin_gerekli
def sepet(request):
    sepet = sepet_bul(request, request.magaza)
    adresler = []
    gunler = []
    if request.user.is_authenticated:
        adresler = list(request.user.adresler.filter(aktif=True)
                        .select_related("mahalle__ilce__il"))
    if sepet:
        gunler = teslimati_tazele(sepet, request.user)

    kalemler = (sepet.kalemler.select_related("magaza_urun__urun__birim")
                if sepet else [])
    hazir, sebep = sepet.siparise_hazir_mi() if sepet else (False, "Sepetiniz boş.")
    return render(request, "siparis/sepet.html", {
        "sepet": sepet,
        "kalemler": kalemler,
        "adresler": adresler,
        "gunler": gunler,
        "hazir": hazir,
        "sebep": sebep,
        "ayarlar": request.satis_ayarlari,
    })


@vitrin_gerekli
@require_POST
def sepete_ekle(request, pk):
    kayit = get_object_or_404(MagazaUrun.objects.select_related("urun__birim"),
                              pk=pk, magaza=request.magaza)
    miktar = _miktar(request.POST.get("miktar")) or kayit.urun.satis_adimi
    sepet = sepet_bul(request, request.magaza, olustur=True)
    try:
        sepet.ekle(kayit, miktar)
    except ValidationError as hata:
        messages.error(request, " ".join(hata.messages))
    else:
        messages.success(request, f"{kayit.urun.ad} sepete eklendi.")
    return redirect(_geri(request, "vitrin"))


@vitrin_gerekli
@require_POST
def kalem_guncelle(request, pk):
    sepet = sepet_bul(request, request.magaza)
    kalem = get_object_or_404(SepetKalemi, pk=pk, sepet=sepet)
    miktar = _miktar(request.POST.get("miktar"))
    if "sil" in request.POST or (miktar is not None and miktar <= 0):
        kalem.delete()
        messages.info(request, f"{kalem.urun.ad} sepetten çıkarıldı.")
        return redirect("sepet")
    if miktar is not None:
        kalem.miktar = miktar
        try:
            kalem.full_clean()
        except ValidationError as hata:
            messages.error(request, " ".join(hata.messages))
        else:
            kalem.save()
    return redirect("sepet")


@vitrin_gerekli
@login_required
@require_POST
def teslimat_sec(request):
    """Sepette adres ve teslim günü seçimi."""
    sepet = sepet_bul(request, request.magaza, olustur=True)
    adres = request.POST.get("adres") or ""
    gun = request.POST.get("gun") or ""
    # Eski davranış korunuyor: geçersiz seçim sessizce yok sayılır, ekran yeniden açılır.
    if kimlik_oku(adres):
        try:
            teslimat_secimi(sepet, request.user, adres_id=kimlik_oku(adres))
        except ValidationError:
            pass
    if kimlik_oku(gun):
        try:
            teslimat_secimi(sepet, request.user, gun_id=kimlik_oku(gun))
        except ValidationError:
            pass
    return redirect("sepet")


@vitrin_gerekli
@login_required
@require_POST
def siparis_ver(request):
    if not request.satis_ayarlari.test_modunda_mi:
        messages.error(request, "Ödeme sistemi henüz açılmadı; sipariş alınamıyor.")
        return redirect("sepet")
    if not (request.POST.get("on_bilgilendirme") and request.POST.get("mesafeli_satis")):
        messages.error(request, "Sipariş için Ön Bilgilendirme Formu'nu okuduğunuzu ve "
                                "Mesafeli Satış Sözleşmesi'ni kabul ettiğinizi işaretleyin.")
        return redirect("sepet")
    sepet = sepet_bul(request, request.magaza)
    if sepet is None:
        return redirect("sepet")
    # Sepet → sipariş → provizyon → bildirim sırası ortak işlevde; API de onu çağırıyor.
    try:
        siparis, provizyon = siparis_ver_islemi(sepet, request.user)
    except ValidationError as hata:
        messages.error(request, " ".join(hata.messages))
        return redirect("sepet")
    except OdemeAlinamadi as hata:
        messages.error(request, f"Ödeme alınamadı: {hata.mesaj}. Sipariş oluşturulmadı; "
                                f"ürünleriniz sepette duruyor.")
        return redirect("sepet")

    messages.success(request, f"Deneme siparişiniz alındı: {siparis.numara}. "
                              f"Kartınızda {para_yaz(provizyon.tutar)} bloke edildi (deneme — "
                              f"gerçek para hareketi yok). Tartımdan sonra yalnızca kesin tutar çekilecek.")
    return redirect("siparis_detay", numara=siparis.numara)

