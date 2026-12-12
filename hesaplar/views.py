"""
Üyelik ekranları: kayıt, giriş, çıkış, hesabım, adreslerim, siparişlerim.

Şifre sıfırlama ve SMS doğrulaması yok: SMS sağlayıcısı seçilmedi. Sağlayıcı
gelince kayıt sonrasına bir kod ekranı girecek.
"""

from django.contrib import messages
from django.db import transaction
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core import turnstile
from core.araclar import kimlik_oku, para_yaz
from core.models import IlgiKaydi, Ilce, Mahalle
from odeme.models import siparis_ozeti
from siparis.islemler import musteri_iptal
from siparis.models import Siparis
from siparis.teslim_onayi import onay_bekliyor_mu, otomatik_onaylandi_mi, teslimi_onayla
from talep.islemler import talep_ac
from talep.models import Talep, TalepGorseli, gorsel_yuklenebilir_mi
from siparis.vitrin_araclari import ziyaretci_sepetini_kat

from . import giris_siniri
from .islemler import (HESAP_SILME_METNI, ZATEN_GELIYORUZ, adres_kapat, bilgileri_guncelle, hesap_kapat, adres_kaydet, adres_sonuc_metni,
                       adres_varsayilan_yap, mahalle_talebi_kaydet)
from .forms import (AdresFormu, GirisFormu, HesapFormu, KayitFormu, MahallemeGelinFormu,
                    TalepFormu)
from .models import Adres, Rol


def _sonraki(request, varsayilan="hesabim"):
    """Girişten sonra gidilecek yer. Başka siteye yönlendirme açığı olmasın."""
    hedef = request.POST.get("next") or request.GET.get("next")
    if hedef and url_has_allowed_host_and_scheme(hedef, {request.get_host()},
                                                 require_https=request.is_secure()):
        return hedef
    return varsayilan


def kayit(request):
    if request.user.is_authenticated:
        return redirect("hesabim")
    form = KayitFormu(request.POST or None)
    if turnstile.robot_mu(request):
        # Doğrulanmamış gönderimde form hiç denetlenmez (kayıtlı numara bilgisi sızmasın).
        messages.error(request, turnstile.HATA_METNI)
        form = KayitFormu(initial=turnstile.ilk_degerler(request))
    elif request.method == "POST" and form.is_valid():
        kullanici = form.kaydet()
        eski_anahtar = request.session.session_key
        login(request, kullanici, backend="django.contrib.auth.backends.ModelBackend")
        ziyaretci_sepetini_kat(request, eski_anahtar)
        messages.success(request, f"Hoş geldiniz, {kullanici.get_short_name()}! "
                                  f"Teslim gününüzü görmek için bir adres ekleyin.")
        return redirect(_sonraki(request, "adres_ekle"))
    return render(request, "hesaplar/kayit.html", {"form": form, "next": _sonraki(request, "")})


def giris(request):
    if request.user.is_authenticated:
        return redirect(_sonraki(request))
    form = GirisFormu(request, request.POST or None)
    if turnstile.robot_mu(request):
        # Şifre denemesi yapılmadan durdurulur: robot şifre deneyemesin.
        messages.error(request, turnstile.HATA_METNI)
        form = GirisFormu(request, initial=turnstile.ilk_degerler(request))
    elif request.method == "POST" and form.is_valid():
        # Django girişte oturum anahtarını değiştirir; ziyaretçi sepetini bulmak
        # için eski anahtarı önceden alıyoruz.
        eski_anahtar = request.session.session_key
        login(request, form.kullanici)
        ziyaretci_sepetini_kat(request, eski_anahtar)
        # Personel işe kendi ekranından başlar: paketleme ve yönetici depodan, kurye rotadan.
        ilk_ekran = {Rol.PAKETLEME: "depo", Rol.MAGAZA_YONETICISI: "depo", Rol.KURYE: "kurye"}
        return redirect(_sonraki(request, ilk_ekran.get(form.kullanici.rol, "vitrin")))
    return render(request, "hesaplar/giris.html", {"form": form, "next": _sonraki(request, "")})


@require_POST
def cikis(request):
    logout(request)
    messages.info(request, "Çıkış yaptınız.")
    return redirect("ana_sayfa")


def hesap_silme(request):
    """
    Hesap silme sayfası (mağazaların istediği dışarıdan erişilebilir adres).
    Girişsiz ziyaretçi nasıl sileceğini okur; girişli üye şifresiyle hesabını kapatır.
    Kural hesaplar/islemler.hesap_kapat'ta; uygulamanın "Hesabımı sil"i de onu çağırıyor.
    """
    hata = ""
    if request.method == "POST" and request.user.is_authenticated:
        if not request.POST.get("onay"):
            hata = "Devam etmek için kutuyu işaretleyin."
        else:
            kapatildi, mesaj = hesap_kapat(request.user, request.POST.get("sifre", ""))
            if kapatildi:
                logout(request)
                return render(request, "hesaplar/hesap_silme.html", {"kapatildi": True, "metin": mesaj})
            hata = mesaj
    return render(request, "hesaplar/hesap_silme.html", {"hata": hata, "metin": HESAP_SILME_METNI})


@login_required
def hesabim(request):
    form = HesapFormu(instance=request.user)
    sifre_formu = PasswordChangeForm(request.user,
                                     request.POST if "sifre" in request.POST else None)
    if request.method == "POST":
        if "bilgiler" in request.POST:
            # Kural hesaplar/islemler.py'de; uygulamanın PATCH /ben/ ucu da aynısını çağırıyor.
            # Web formu işaretsiz kutuyu göndermez: duyuru izni açıkça yazılıyor.
            veri = {"ad_soyad": request.POST.get("ad_soyad", ""), "eposta": request.POST.get("eposta", ""),
                    "duyuru_izni": request.POST.get("duyuru_izni", "")}
            kaydedildi, form = bilgileri_guncelle(request.user, veri)
            if kaydedildi:
                messages.success(request, "Bilgileriniz kaydedildi.")
                return redirect("hesabim")
        if "sifre" in request.POST and giris_siniri.sifre_denemesi(request.user):
            # Form doğrulanmaz: eski şifreye hiç bakılmasın (deneme sınırı).
            messages.error(request, giris_siniri.SIFRE_SINIR_METNI)
            return redirect("hesabim")
        if "sifre" in request.POST and "old_password" not in sifre_formu.errors:
            giris_siniri.sifre_dogru(request.user)
        if "sifre" in request.POST and sifre_formu.is_valid():
            sifre_formu.save()
            update_session_auth_hash(request, sifre_formu.user)  # oturum kapanmasın
            messages.success(request, "Şifreniz değiştirildi.")
            return redirect("hesabim")

    adres = request.user.varsayilan_adres
    return render(request, "hesaplar/hesabim.html", {
        "form": form,
        "sifre_formu": sifre_formu,
        "adres": adres,
        "hizmet": adres.hizmet_mahallesi if adres else None,
        "adres_sayisi": request.user.adresler.filter(aktif=True).count(),
        "son_siparis": request.user.siparisler.first(),
    })


# -- adresler --------------------------------------------------------------
@login_required
def adresler(request):
    kayitlar = (request.user.adresler.filter(aktif=True)
                .select_related("mahalle__ilce__il"))
    return render(request, "hesaplar/adresler.html", {"adresler": kayitlar})


@login_required
def adres_formu(request, pk=None):
    adres = get_object_or_404(Adres, pk=pk, uye=request.user, aktif=True) if pk else None
    if request.method == "POST":
        # Kural hesaplar/islemler.py'de; uygulamanın adres ucu da aynısını çağırıyor.
        kayit, form = adres_kaydet(request.user, request.POST, adres)
        if kayit:
            yerel, metin = adres_sonuc_metni(kayit)
            (messages.success if yerel else messages.warning)(request, metin)
            return redirect(_sonraki(request, "adresler"))
    else:
        form = AdresFormu(instance=adres, uye=request.user,
                          initial={"ilce": request.GET.get("ilce")} if request.GET.get("ilce") else None)
    # Seçili ilçenin mahalle listesi yüklü değilse (Beyşehir dışı) adres yerine davet gösterilir.
    ilce = form.fields["ilce"].queryset.filter(pk=kimlik_oku(form["ilce"].value()) or 0).first()
    return render(request, "hesaplar/adres_form.html", {
        "form": form, "adres": adres,
        "ilce_bos": bool(ilce) and not ilce.mahalleler.exists(),
    })


@login_required
@require_POST
def adres_ilgi(request):
    """
    Mahallesi yüklü olmayan ilçeden gelen talep: adres açılmaz, ilgi kaydı açılır.

    Mahallesiz adres kurye için anlamsız; ama müşteri çıkmaz sokakta da kalmasın.
    "Nereye talep var" listesi kendiliğinden birikir; kargo ve yeni mağaza sırası
    gelince hangi mahallelerin verisi gerektiği buradan okunur.
    """
    ilce = Ilce.objects.select_related("il").filter(pk=request.POST.get("ilce") or 0).first()
    mahalle_adi = (request.POST.get("ilgi_mahalle") or "").strip()[:80]
    if ilce is None or ilce.mahalleler.exists():
        return redirect("adres_ekle")
    if not mahalle_adi:
        messages.error(request, "Mahallenizin adını yazın.")
        return redirect(f"{reverse('adres_ekle')}?ilce={ilce.pk}")
    # Aynı üye aynı yeri iki kez yazarsa liste çoğalmasın.
    IlgiKaydi.objects.get_or_create(
        uye=request.user, ilce=ilce, mahalle_adi=mahalle_adi,
        defaults={"eposta": request.user.eposta, "telefon": request.user.telefon,
                  "kaynak": "adres formu · kargo talebi"})
    messages.success(request, "Teşekkürler, haber vereceğiz. Bölgenize gönderim açıldığında "
                              "ilk sizi arayacağız.")
    return redirect("adresler")


@login_required
@require_POST
def adres_varsayilan(request, pk):
    adres = adres_varsayilan_yap(get_object_or_404(Adres, pk=pk, uye=request.user, aktif=True))
    messages.success(request, f"“{adres.baslik}” varsayılan adresiniz oldu.")
    return redirect("adresler")


@login_required
@require_POST
def adres_sil(request, pk):
    """Adres silinmez, kapatılır (bkz. islemler.adres_kapat)."""
    adres_kapat(get_object_or_404(Adres, pk=pk, uye=request.user, aktif=True))
    messages.info(request, "Adres silindi.")
    return redirect("adresler")


def ilceler(request):
    """Adres formu için: seçilen ilin ilçeleri."""
    il = request.GET.get("il", "")
    kayitlar = Ilce.objects.filter(il_id=kimlik_oku(il)).values("pk", "ad") if kimlik_oku(il) else []
    return JsonResponse({"secenekler": list(kayitlar)})


def mahalleler(request):
    """Adres formu için: seçilen ilçenin mahalleleri."""
    ilce = request.GET.get("ilce", "")
    kayitlar = (Mahalle.objects.filter(ilce_id=kimlik_oku(ilce)).values("pk", "ad")
                if kimlik_oku(ilce) else [])
    return JsonResponse({"secenekler": list(kayitlar)})


def mahalle_bilgi(request, pk):
    """
    Mahalle seçilince bilgi kutusu: kurye gidiyor mu, hangi gün.
    Müşteri bunu adresi kaydetmeden, formda öğrensin — sipariş sonunda değil.
    """
    mahalle = get_object_or_404(Mahalle, pk=pk)
    hizmet = mahalle.yerel_hizmet()
    if hizmet is None:
        return JsonResponse({"yerel": False, "mahalle": mahalle.ad})
    kural = hizmet.haftalik_gunler.filter(aktif=True).first()
    kesim = ""
    if kural:
        once = "bir gün" if kural.kesim_gun_farki == 1 else f"{kural.kesim_gun_farki} gün"
        kesim = f"{once} önce {kural.kesim_saati:%H.%M}"
    return JsonResponse({"yerel": True, "mahalle": mahalle.ad,
                         "gunler": hizmet.teslim_gunleri_metni(), "kesim": kesim})


def mahalleme_gelin(request):
    """
    Herkese açık "mahallemde de Bostanhane olsun" sayfası.

    Kayıtlar talep haritasında mahalle mahalle sayılıyor; şube kararı bu sayıdan
    çıkacak. Bu yüzden aynı kişi aynı mahalleyi iki kez gönderirse yeni kayıt
    açılmıyor, zaten gittiğimiz mahalle için de hiç açılmıyor — sayı şişmesin.
    """
    if turnstile.robot_mu(request):
        messages.error(request, turnstile.HATA_METNI)
        form = MahallemeGelinFormu(initial=turnstile.ilk_degerler(request))
    elif request.method == "POST":
        form = MahallemeGelinFormu(request.POST)
        if form.is_valid():
            # Kural ortak yerde (hesaplar/islemler.py): mobil uygulama da aynısını çağırıyor.
            sonuc, mesaj = mahalle_talebi_kaydet(
                form.cleaned_data, uye=request.user if request.user.is_authenticated else None)
            messages.success(request, mesaj)
            if sonuc == ZATEN_GELIYORUZ:
                return redirect("vitrin")
            return redirect("mahalleme_gelin")
    else:
        baslangic = {}
        if request.user.is_authenticated:
            baslangic = {"ad_soyad": request.user.ad_soyad, "telefon": request.user.telefon,
                         "eposta": request.user.eposta}
        form = MahallemeGelinFormu(initial=baslangic)
    return render(request, "hesaplar/mahalleme_gelin.html", {"form": form})


# -- siparişler ------------------------------------------------------------
@login_required
def siparislerim(request):
    kayitlar = (request.user.siparisler
                .select_related("teslim_takvimi")
                .prefetch_related("kalemler"))
    return render(request, "hesaplar/siparisler.html", {"siparisler": kayitlar})


@login_required
def siparis_detay(request, numara):
    siparis = get_object_or_404(
        Siparis.objects.select_related("teslim_takvimi").prefetch_related("kalemler"),
        numara=numara, uye=request.user)
    return render(request, "hesaplar/siparis_detay.html", _detay_baglami(siparis))


def _detay_baglami(siparis, talep_formu=None):
    # Sorun bildirme hakkı teslim onayından sonra da sürer (süre içinde): onay,
    # kusurlu ürün bildirme hakkını kaldırmıyor.
    acilabilir, sebep = Talep.acilabilir_mi(siparis)
    fotograf = gorsel_yuklenebilir_mi()
    return {
        "siparis": siparis,
        # Para durumu defterden: müşteri ekstresinde iki satır görecek (çekim + serbest
        # kalan), sayıyı önceden söylemek "neden iki hareket var" sorusunu önlüyor.
        "odeme": siparis_ozeti(siparis),
        "onay_bekliyor": onay_bekliyor_mu(siparis),
        "otomatik_onaylandi": otomatik_onaylandi_mi(siparis),
        "talepler": siparis.talepler.select_related("kalem").prefetch_related("gorseller"),
        "talep_acilabilir": acilabilir,
        "talep_formu": talep_formu or (TalepFormu(siparis=siparis, fotograf=fotograf)
                                       if acilabilir else None),
        "fotograf_acik": fotograf,
    }


@login_required
@require_POST
def teslim_onayi(request, numara):
    """"Eksiksiz teslim aldım"."""
    siparis = get_object_or_404(Siparis, numara=numara, uye=request.user)
    try:
        teslimi_onayla(siparis)
    except ValidationError as hata:
        messages.error(request, " ".join(hata.messages))
    else:
        messages.success(request, "Teşekkürler, teslim aldığınızı onayladınız.")
    return redirect("siparis_detay", numara=numara)


@login_required
@require_POST
def talep_bildir(request, numara):
    """"Bir sorun var": talep açar, varsa fotoğrafları ekler."""
    siparis = get_object_or_404(Siparis.objects.prefetch_related("kalemler"),
                                numara=numara, uye=request.user)
    form = TalepFormu(request.POST, request.FILES, siparis=siparis,
                      fotograf=gorsel_yuklenebilir_mi())
    if not form.is_valid():
        messages.error(request, "Bildirim gönderilemedi; formdaki uyarılara bakın.")
        return render(request, "hesaplar/siparis_detay.html",
                      _detay_baglami(siparis, talep_formu=form), status=400)
    veri = form.cleaned_data
    try:
        with transaction.atomic():
            talep = talep_ac(siparis, request.user, veri["tur"], veri["aciklama"],
                             kalem=veri["kalem"])
            baslangic = talep.gorseller.count()
            yeni = veri.get("fotograflar") or []
            # Açık talep varsa talep_ac onu döner; fotoğraflar ona eklenir. Sınır
            # talebin toplamında, yoksa her gönderimde 3 daha eklenebilirdi.
            if yeni and baslangic + len(yeni) > TalepFormu.EN_FAZLA_FOTOGRAF:
                raise ValidationError(
                    f"Bir bildirime en fazla {TalepFormu.EN_FAZLA_FOTOGRAF} fotoğraf eklenebilir; "
                    f"bu bildirimde {baslangic} fotoğraf var.")
            for sira, resim in enumerate(veri.get("fotograflar") or [], start=baslangic):
                TalepGorseli.objects.create(talep=talep, gorsel=resim, sira=sira)
    except ValidationError as hata:
        messages.error(request, " ".join(hata.messages))
    else:
        messages.success(request, "Bildiriminiz mağazaya iletildi. İnceleyip size dönecekler.")
    return redirect("siparis_detay", numara=numara)


@login_required
def siparis_sozlesmesi(request, numara):
    """Müşteri hangi sözleşmeyi kabul ettiğini sonradan görebilsin: sipariş bilgileriyle dolu hâli."""
    siparis = get_object_or_404(Siparis.objects.prefetch_related("kalemler"),
                                numara=numara, uye=request.user)
    return render(request, "yasal/mesafeli_satis.html", {"siparis": siparis})


@login_required
@require_POST
def siparis_iptal(request, numara):
    siparis = get_object_or_404(Siparis, numara=numara, uye=request.user)
    # İptal → bloke çözme → iptal mesajı sırası ortak işlevde; API de onu çağırıyor.
    try:
        cozum, uyari = musteri_iptal(siparis, request.user)
    except ValidationError as hata:
        messages.error(request, " ".join(hata.messages))
        return redirect("siparis_detay", numara=numara)
    messages.success(request, f"{siparis.numara} numaralı sipariş iptal edildi.")
    if uyari:
        messages.warning(request, uyari)
    elif cozum is not None and cozum.basarili_mi:
        messages.info(request, f"Kartınızdaki {para_yaz(cozum.tutar)} bloke çözüldü.")
    return redirect("siparis_detay", numara=numara)

