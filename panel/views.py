"""
Telefon paneli (`/panel/`) — mağaza yöneticisinin cebindeki yönetim ekranı.

Talimat 06.12. Masaüstünde `/yonetim/` (Django paneli) olduğu gibi duruyor; bu ona
ek, onun yerine geçmiyor. PWA: siteden açılır, "ana ekrana ekle" denir.

Kurallar (talimat §0):
- **Yeni model, yeni iş mantığı yok.** Durum geçişi `siparis/islemler.py`'den,
  alım listesi `depo/alim.py`'den, takvim ufku `TeslimTakvimi.ufuk`'tan,
  fiyat okuma `katalog/admin.py`'deki `fiyat_oku`'dan, kargo bilgisi
  `api/views.py`'deki `KARGO_BILGISI`'nden geliyor.
- **Mağaza izolasyonu sorguda.** Her sorgu `request.magaza` ile süzülür; başka
  mağazanın kaydı veritabanından hiç gelmez (adres çubuğuna numara yazan 404 alır).
- **Para hareketi yok.** İade, çekim, provizyon bu panelden yapılmaz; ödeme
  bilgisi yalnız okunur. Telefonda yanlış dokunuş pahalıya patlar.

Girenler: süper admin ve mağaza yöneticisi. Paketleme, kurye ve üye 403 alır.
"""

from datetime import timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, Q, Sum
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from core.araclar import kimlik_oku, para_yaz
from core.management.commands.takvim_tazele import UYARI_ESIGI
from core.models import TeslimTakvimi
from hesaplar.erisim import personel_gerekli
from hesaplar.models import Rol, telefon_duzelt
from katalog.models import Kategori, MagazaUrun
from siparis.islemler import teslim_edildi_yap, yola_cikti_yap
from siparis.models import Kanal, Siparis
from talep.models import Talep

# Paketleme ve kurye kendi ekranlarını kullanır (talimat 06.12: "bu panele girmez").
PANEL_ROLLERI = {Rol.MAGAZA_YONETICISI}


def panel_gerekli(gorunum):
    """Süper admin ve mağaza yöneticisi girer; diğer roller 403. Veri hiç önbelleğe alınmaz."""
    return never_cache(personel_gerekli(PANEL_ROLLERI, "Yönetim paneli", yasak_403=True)(gorunum))


D = Siparis.Durum

# Süzgeç adı → durumlar. "Bugün" ekranındaki sayılar ile Siparişler listesi
# aynı tanımı kullanıyor: sayıya dokunan, o sayının listesini görür.
DURUM_GRUPLARI = {
    "hazirlanacak": ("Hazırlanacak", [D.ALINDI, D.KESILDI]),
    "hazirlandi": ("Hazırlandı", [D.HAZIRLANIYOR]),
    "yolda": ("Yolda", [D.YOLDA]),
    "teslim": ("Teslim edildi", [D.TESLIM_EDILDI]),
    "edilemedi": ("Teslim edilemedi", [D.TESLIM_EDILEMEDI]),
    "iptal": ("İptal", [D.IPTAL]),
}

ZAMAN_SUZGECLERI = [("bugun", "Bugün"), ("yarin", "Yarın"), ("hafta", "Bu hafta"), ("tumu", "Tümü")]

# Telefon panelinden izin verilen elle geçişler. `/yonetim/`'deki iki işlemin
# (yola çıktı, teslim edildi) dar hâli: geçiş kuralı ve bildirim islemler.py'de,
# burada yalnız hangi durumda düğmenin görüneceği. Hazırlanmamış (parası çekilmemiş)
# siparişi telefondan "teslim edildi" yapmak para almadan ürün vermek olurdu.
GECISLER = {
    "yola": ("Yola çıktı olarak işaretle", {D.HAZIRLANIYOR}, yola_cikti_yap),
    "teslim": ("Teslim edildi olarak işaretle", {D.YOLDA}, teslim_edildi_yap),
}

LISTE_SINIRI = 100


def _siparisler(magaza):
    return Siparis.objects.filter(magaza=magaza)


def _gune_gore(sorgu, tarih):
    return sorgu.filter(teslim_takvimi__tarih=tarih)


def _istek_json_mu(request):
    return request.headers.get("X-Requested-With") == "fetch"


# ==========================================================================
# BUGÜN
# ==========================================================================
@panel_gerekli
def bugun(request):
    magaza = request.magaza
    simdi = timezone.localtime()
    bugun_t = simdi.date()
    yarin_t = bugun_t + timedelta(days=1)

    # -- kesim şeridi: sıradaki kesim. Kalan süre sunucuda hesaplanıyor;
    # telefon yalnız geri sayıyor (telefonun saati yanlış olabilir).
    sonraki_kesim = (TeslimTakvimi.objects
                     .filter(hizmet_mahallesi__magaza=magaza, durum=TeslimTakvimi.Durum.ACIK,
                             kesim_zamani__gt=simdi)
                     .select_related("hizmet_mahallesi__mahalle")
                     .order_by("kesim_zamani").first())
    kesim = None
    if sonraki_kesim:
        kesim = {
            "mahalle": sonraki_kesim.hizmet_mahallesi.mahalle.ad,
            "tarih": sonraki_kesim.tarih,
            "zaman": timezone.localtime(sonraki_kesim.kesim_zamani),
            "kalan_saniye": int((sonraki_kesim.kesim_zamani - simdi).total_seconds()),
        }

    # -- bugünün sayıları
    gun_sorgusu = _gune_gore(_siparisler(magaza), bugun_t)
    sayilar = {r["durum"]: r["adet"] for r in gun_sorgusu.values("durum").annotate(adet=Count("pk"))}
    kutular = [{"anahtar": "", "ad": "Teslim edilecek",
                "adet": sum(a for d, a in sayilar.items() if d != D.IPTAL)}]
    for anahtar in ("hazirlanacak", "yolda", "teslim", "edilemedi"):
        ad, durumlar = DURUM_GRUPLARI[anahtar]
        kutular.append({"anahtar": anahtar, "ad": ad,
                        "adet": sum(sayilar.get(d, 0) for d in durumlar)})

    # -- ciro: bugün teslim edilenler. Deneme siparişi raporlarda sayılmaz.
    teslim_edilen = gun_sorgusu.filter(durum=D.TESLIM_EDILDI, test_siparisi=False)
    ciro = teslim_edilen.aggregate(t=Sum("toplam"))["t"]
    ciro_adet = teslim_edilen.count()

    # -- yarın
    yarin_sorgu = _gune_gore(_siparisler(magaza), yarin_t).exclude(durum=D.IPTAL)
    yarin = {
        "adet": yarin_sorgu.count(),
        "mahalleler": list(yarin_sorgu.values("teslim_takvimi__hizmet_mahallesi__mahalle__ad")
                           .annotate(adet=Count("pk"))
                           .order_by("teslim_takvimi__hizmet_mahallesi__sira")),
    }

    # -- dikkat kutusu: yalnız bir şey varsa görünür
    dikkat = []
    edilemedi = sayilar.get(D.TESLIM_EDILEMEDI, 0)
    if edilemedi:
        dikkat.append({"metin": f"{edilemedi} sipariş bugün teslim edilemedi",
                       "adres": "?zaman=bugun&durum=edilemedi", "sayfa": "panel_siparisler"})
    acik_talep = Talep.objects.filter(siparis__magaza=magaza,
                                      durum__in=[Talep.Durum.ACIK, Talep.Durum.INCELENIYOR]).count()
    if acik_talep:
        dikkat.append({"metin": f"{acik_talep} sorun bildirimi cevap bekliyor",
                       "adres": "", "sayfa": "panel_talepler"})
    tukenen = MagazaUrun.objects.filter(magaza=magaza, aktif=True,
                                        durum=MagazaUrun.Durum.TUKENDI).count()
    if tukenen:
        dikkat.append({"metin": f"{tukenen} ürün tükendi olarak duruyor",
                       "adres": "?durum=tukendi", "sayfa": "panel_urunler"})
    ufuk = TeslimTakvimi.ufuk(bugun_t, magaza=magaza)
    if ufuk is None:
        dikkat.append({"metin": "Takvimde ileride açık teslim günü yok — site sipariş alamıyor",
                       "adres": "", "sayfa": ""})
    elif ufuk[0] < UYARI_ESIGI:
        dikkat.append({"metin": f"Takvim {ufuk[0]} gün sonra bitiyor ({ufuk[1]:%d.%m}) — "
                                "haftalık teslim kurallarına bakın",
                       "adres": "", "sayfa": ""})

    return render(request, "panel/bugun.html", {
        "sekme": "bugun", "kesim": kesim, "kutular": kutular,
        "ciro": para_yaz(ciro or 0), "ciro_adet": ciro_adet,
        "yarin": yarin, "yarin_tarih": yarin_t, "dikkat": dikkat, "bugun_tarih": bugun_t,
    })


# ==========================================================================
# SİPARİŞLER
# ==========================================================================
def _zamana_gore(sorgu, zaman):
    bugun_t = timezone.localdate()
    if zaman == "bugun":
        return sorgu.filter(teslim_takvimi__tarih=bugun_t)
    if zaman == "yarin":
        return sorgu.filter(teslim_takvimi__tarih=bugun_t + timedelta(days=1))
    if zaman == "hafta":
        pazar = bugun_t + timedelta(days=6 - bugun_t.weekday())
        return sorgu.filter(teslim_takvimi__tarih__range=(bugun_t, pazar))
    return sorgu


@panel_gerekli
def siparisler(request):
    zaman = request.GET.get("zaman") or "bugun"
    if zaman not in dict(ZAMAN_SUZGECLERI):
        zaman = "bugun"
    durum = request.GET.get("durum") or ""
    if durum not in DURUM_GRUPLARI:
        durum = ""
    arama = (request.GET.get("q") or "").strip()

    sorgu = _siparisler(request.magaza)
    if arama:
        # Arama zaman süzgecini yok sayar: numarayı soran siparişin gününü bilmiyor olabilir.
        rakamlar = "".join(c for c in arama if c.isdigit())
        kosul = Q(numara__icontains=arama)
        telefon = telefon_duzelt(arama) if len(rakamlar) >= 7 else ""
        if telefon:
            kosul |= Q(uye__telefon__contains=telefon) | Q(teslim_telefon__contains=telefon)
        elif rakamlar:
            kosul |= Q(numara__endswith=rakamlar)
        sorgu = sorgu.filter(kosul)
    else:
        sorgu = _zamana_gore(sorgu, zaman)
    if durum:
        sorgu = sorgu.filter(durum__in=DURUM_GRUPLARI[durum][1])

    toplam_adet = sorgu.count()
    # Gün süzgecinde teslim sırası (depo ve kurye de böyle bakıyor); "Tümü" ve
    # aramada en yeni üstte.
    sira = (["-olusturuldu"] if zaman == "tumu" or arama else
            ["teslim_takvimi__tarih", "teslim_takvimi__hizmet_mahallesi__sira", "numara"])
    liste = (sorgu.select_related("uye", "teslim_takvimi__hizmet_mahallesi__mahalle")
             .prefetch_related("paketler").order_by(*sira)[:LISTE_SINIRI])

    return render(request, "panel/siparisler.html", {
        "sekme": "siparisler", "siparisler": liste, "toplam_adet": toplam_adet,
        "sinir": LISTE_SINIRI, "zaman": zaman, "durum": durum, "arama": arama,
        "zaman_suzgecleri": ZAMAN_SUZGECLERI,
        "durum_suzgecleri": [(k, v[0]) for k, v in DURUM_GRUPLARI.items()],
    })


def _siparis_bul(request, numara):
    return get_object_or_404(_siparisler(request.magaza).select_related(
        "uye", "teslim_takvimi__hizmet_mahallesi__mahalle"), numara=numara)


@panel_gerekli
def siparis(request, numara):
    s = _siparis_bul(request, numara)
    zaman_cizgisi = [
        ("Sipariş alındı", s.olusturuldu),
        ("Kesildi", s.kesildi_zamani),
        ("Hazırlandı", s.hazirlandi_zamani),
        ("Teslim edildi", s.teslim_zamani),
        ("Teslim edilemedi", s.teslim_edilemedi_zamani),
        ("Müşteri onayladı", s.onay_zamani),
    ]
    zaman_cizgisi = [(ad, timezone.localtime(z)) for ad, z in zaman_cizgisi if z]
    zaman_cizgisi.sort(key=lambda x: x[1])
    gecisler = [(anahtar, ad) for anahtar, (ad, durumlar, _) in GECISLER.items()
                if s.durum in durumlar]
    return render(request, "panel/siparis.html", {
        "sekme": "siparisler", "s": s,
        "kalemler": list(s.kalemler.all()),
        "paketler": list(s.paketler.all()),
        "zaman_cizgisi": zaman_cizgisi, "gecisler": gecisler,
        "talepler": list(s.talepler.all()),
    })


@panel_gerekli
@require_POST
def siparis_durum(request, numara):
    s = _siparis_bul(request, numara)
    islem = request.POST.get("islem")
    if islem not in GECISLER:
        raise Http404
    ad, durumlar, islev = GECISLER[islem]
    if s.durum not in durumlar or not islev(s):
        messages.error(request, f"Bu sipariş şu an “{s.get_durum_display()}”; bu işlem yapılamaz.")
    else:
        messages.success(request, f"{s.numara}: {s.get_durum_display()}. Müşteriye bildirildi.")
    return redirect("panel_siparis", numara=s.numara)


# ==========================================================================
# ÜRÜNLER
# ==========================================================================
@panel_gerekli
def urunler(request):
    magaza = request.magaza
    arama = (request.GET.get("q") or "").strip()
    kategori = request.GET.get("kategori") or ""
    durum = request.GET.get("durum") or ""

    sorgu = (MagazaUrun.objects.filter(magaza=magaza, urun__aktif=True)
             .select_related("urun__kategori", "urun__birim"))
    kategoriler = list(Kategori.objects.filter(aktif=True, urunler__magaza_kayitlari__magaza=magaza)
                       .distinct().order_by("sira", "ad"))
    if arama:
        sorgu = sorgu.filter(urun__ad__icontains=arama)
    if kimlik_oku(kategori):
        sorgu = sorgu.filter(urun__kategori_id=kimlik_oku(kategori))
    if durum == "tukendi":
        sorgu = sorgu.filter(durum=MagazaUrun.Durum.TUKENDI)
    sorgu = sorgu.order_by("urun__kategori__sira", "sira", "urun__ad")
    return render(request, "panel/urunler.html", {
        "sekme": "urunler", "urunler": sorgu, "kategoriler": kategoriler,
        "arama": arama, "kategori": kategori, "durum": durum,
    })


def _urun_bul(request, pk):
    # Mağaza kaydı değişiyor, ürünün kendisi değil (fiyat mağaza başına tutulur).
    return get_object_or_404(MagazaUrun.objects.select_related("urun__birim"),
                             pk=pk, magaza=request.magaza)


def _urun_cevabi(request, kayit, hata=None, mesaj=""):
    if _istek_json_mu(request):
        kart = render_to_string("panel/_urun_karti.html", {"mu": kayit}, request=request)
        return JsonResponse({"tamam": hata is None, "mesaj": hata or mesaj, "kart": kart},
                            status=400 if hata else 200)
    if hata:
        messages.error(request, hata)
    else:
        messages.success(request, mesaj)
    return redirect(reverse("panel_urunler") + f"#urun-{kayit.pk}")


def _kaydet(kayit):
    """Model kuralları (`MagazaUrun.clean`) yönetim panelindeki gibi denetlenir."""
    try:
        kayit.full_clean()
    except ValidationError as hata:
        return " ".join(m for mesajlar in hata.message_dict.values() for m in mesajlar)
    kayit.save()
    return None


@panel_gerekli
@require_POST
def urun_fiyat(request, pk):
    from katalog.admin import fiyat_oku   # Ürünler listesindeki satır içi fiyatla aynı okuma

    kayit = _urun_bul(request, pk)
    metin = request.POST.get("fiyat", "")
    try:
        fiyat = fiyat_oku(metin)
    except ValueError:
        fiyat = None
    if fiyat is None:
        kayit.refresh_from_db()
        return _urun_cevabi(request, kayit, hata=f"“{metin}” fiyat olarak okunamadı.")
    kayit.fiyat = fiyat
    hata = _kaydet(kayit)
    if hata:
        kayit.refresh_from_db()
    return _urun_cevabi(request, kayit, hata=hata,
                        mesaj=f"{kayit.urun.ad}: {para_yaz(fiyat)} kaydedildi.")


@panel_gerekli
@require_POST
def urun_anahtar(request, pk):
    kayit = _urun_bul(request, pk)
    alan = request.POST.get("alan")
    if alan == "tezgah":
        kayit.aktif = not kayit.aktif
        mesaj = f"{kayit.urun.ad} {'tezgâhta' if kayit.aktif else 'tezgâhtan kalktı'}."
    elif alan == "tukendi":
        tukendi = kayit.durum != MagazaUrun.Durum.TUKENDI
        kayit.durum = MagazaUrun.Durum.TUKENDI if tukendi else MagazaUrun.Durum.SATISTA
        mesaj = f"{kayit.urun.ad} {'tükendi' if tukendi else 'yeniden satışta'}."
    else:
        raise Http404
    hata = _kaydet(kayit)
    if hata:
        kayit.refresh_from_db()
    return _urun_cevabi(request, kayit, hata=hata, mesaj=mesaj)


@panel_gerekli
@require_POST
def urun_stok(request, pk):
    """
    Stok ekleme (mal kabul). Satışta stok kendiliğinden düşüyor; telefondan yalnız
    artırılır. Kural Ürünler listesindeki “ekle / çıkar” ile ortak (katalog/admin.py).
    Fire ve sayım düzeltmesi masaüstü panelinde.
    """
    from katalog.admin import stok_hareketi_isle
    from katalog.models import StokHareketi

    kayit = _urun_bul(request, pk)
    metin = request.POST.get("miktar", "").strip()
    once = kayit.stok
    hata = stok_hareketi_isle(kayit, metin, StokHareketi.Tur.MAL_KABUL, request.user)
    kayit.refresh_from_db()
    if hata is None and kayit.stok == once:
        hata = "Eklenecek miktarı yazın."
    return _urun_cevabi(request, kayit, hata=hata,
                        mesaj=f"{kayit.urun.ad}: stoğa eklendi.")


# ==========================================================================
# DAHA FAZLASI
# ==========================================================================
@panel_gerekli
def daha(request):
    return render(request, "panel/daha.html", {"sekme": "daha"})


def _alim_gunu(magaza):
    """Varsayılan gün: bugünden itibaren ilk kesilmiş gün; yoksa ilk teslim günü."""
    bugun_t = timezone.localdate()
    takvim = (TeslimTakvimi.objects.filter(hizmet_mahallesi__magaza=magaza, tarih__gte=bugun_t)
              .exclude(durum=TeslimTakvimi.Durum.IPTAL))
    ilk = (takvim.filter(durum=TeslimTakvimi.Durum.KESILDI).order_by("tarih").first()
           or takvim.order_by("tarih").first())
    return ilk.tarih if ilk else bugun_t


@panel_gerekli
def alim(request):
    from datetime import date

    from depo.alim import alim_verisi, komsu_teslim_gunleri   # hesap depo ekranıyla ortak

    try:
        gun = date.fromisoformat(request.GET.get("tarih", ""))
    except ValueError:
        gun = _alim_gunu(request.magaza)
    veri = alim_verisi(request.magaza, gun)
    onceki, sonraki = komsu_teslim_gunleri(request.magaza, gun)
    return render(request, "panel/alim.html", {
        "sekme": "daha", "gun": gun, "veri": veri,
        "onceki": onceki, "sonraki": sonraki,
    })


@panel_gerekli
def kargo(request):
    from api.views import KARGO_BILGISI   # kargo kanalının açık olup olmadığı tek yerde

    gonderiler = []
    if KARGO_BILGISI["acik"]:
        gonderiler = (_siparisler(request.magaza).filter(kanal=Kanal.KARGO)
                      .exclude(durum=D.IPTAL).select_related("uye").order_by("-olusturuldu")[:50])
    return render(request, "panel/kargo.html", {
        "sekme": "daha", "acik": KARGO_BILGISI["acik"], "gonderiler": gonderiler,
    })


@panel_gerekli
def talepler(request):
    sorun_bildirimleri = (Talep.objects.filter(siparis__magaza=request.magaza)
                          .select_related("siparis", "kalem")
                          .prefetch_related("gorseller").order_by("-olusturuldu")[:50])
    # Mahalle talepleri (İlgi kayıtları) hiçbir mağazaya bağlı değil ve kişisel veri
    # taşıyor; yönetim panelinde olduğu gibi yalnız süper admin görür.
    mahalle_talepleri = []
    if request.user.super_admin_mi:
        from core.models import IlgiKaydi
        mahalle_talepleri = (IlgiKaydi.objects.select_related("mahalle", "ilce")
                             .order_by("-olusturuldu")[:50])
    # İkisi bir arada, yenisi üstte.
    akis = sorted(
        [{"tur": "sorun", "zaman": t.olusturuldu, "k": t} for t in sorun_bildirimleri]
        + [{"tur": "mahalle", "zaman": i.olusturuldu, "k": i} for i in mahalle_talepleri],
        key=lambda x: x["zaman"], reverse=True)
    return render(request, "panel/talepler.html", {
        "sekme": "daha", "akis": akis, "super_admin": request.user.super_admin_mi,
    })


@panel_gerekli
def ozet(request):
    """Son 7 günün sipariş sayısı ve cirosu (teslim gününe göre). Deneme sayılmaz."""
    bugun_t = timezone.localdate()
    ilk = bugun_t - timedelta(days=6)
    sorgu = (_siparisler(request.magaza)
             .filter(teslim_takvimi__tarih__range=(ilk, bugun_t), test_siparisi=False)
             .exclude(durum=D.IPTAL)
             .values("teslim_takvimi__tarih")
             .annotate(adet=Count("pk"),
                       teslim=Count("pk", filter=Q(durum=D.TESLIM_EDILDI)),
                       ciro=Sum("toplam", filter=Q(durum=D.TESLIM_EDILDI))))
    gunler = {r["teslim_takvimi__tarih"]: r for r in sorgu}
    satirlar = []
    for i in range(7):
        g = bugun_t - timedelta(days=i)
        r = gunler.get(g, {})
        satirlar.append({"tarih": g, "adet": r.get("adet", 0), "teslim": r.get("teslim", 0),
                         "ciro": para_yaz(r.get("ciro") or 0)})
    toplam_ciro = sum((r.get("ciro") or 0) for r in gunler.values())
    return render(request, "panel/ozet.html", {
        "sekme": "daha", "satirlar": satirlar, "toplam_ciro": para_yaz(toplam_ciro),
        "toplam_adet": sum(r["adet"] for r in satirlar),
    })


# ==========================================================================
# PWA — service worker ve çevrimdışı sayfası
# ==========================================================================
def service_worker(request):
    yanit = HttpResponse(render_to_string("panel/sw.js"), content_type="application/javascript")
    yanit["Cache-Control"] = "no-cache"     # yeni sürüm hemen alınsın
    return yanit


def cevrimdisi(request):
    """Bağlantı yokken gösterilen sayfa. Veri yok: yalnız kabuk önbelleğe girer."""
    return render(request, "panel/cevrimdisi.html")
