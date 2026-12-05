"""
Bostanhane — sipariş yönetim paneli

Bu dosya `siparis/admin.py` yerine geçer.

Panelde iki liste var:

**Siparişler** — günlük iş. Mağaza yöneticisi buradan siparişi görür, durumunu
ilerletir, tartım sonrası tutarı kontrol eder.

**Sepetler** — yalnızca okunur. "Müşteri sepete ekledi ama sipariş vermedi" durumunu
görmek için; terk edilen sepet, fiyatın mı yoksa kesim saatinin mi engellediğini
anlamaya yarar.

Paketleme ve kurye ekranları ayrı yazılacak (Adım 6); burası yönetici gözü.
"""

from datetime import timedelta

from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe

from core.admin_araclar import MagazaKisitliAdmin, MenudeGizli
from core.araclar import para_yaz as para   # 42,90 ₺ — tek biçimleyici, core/araclar.py'de

from .models import Paket, Sepet, SepetKalemi, Siparis, SiparisKalemi


# ==========================================================================
# SEPET
# ==========================================================================
class SepetKalemiSatiri(admin.TabularInline):
    model = SepetKalemi
    extra = 0
    fields = ("magaza_urun", "miktar", "tutar_gosterim")
    readonly_fields = ("magaza_urun", "miktar", "tutar_gosterim")
    can_delete = False

    @admin.display(description="tutar")
    def tutar_gosterim(self, nesne):
        return para(nesne.tutar)

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Sepet)
class SepetAdmin(MenudeGizli, MagazaKisitliAdmin, admin.ModelAdmin):
    magaza_yolu = "magaza"

    list_display = ("sahip", "magaza", "kalem_adedi", "ara_toplam_gosterim",
                    "teslim_takvimi", "guncellendi")
    list_filter = ("magaza", "teslim_takvimi__tarih")
    search_fields = ("uye__ad_soyad", "uye__telefon")
    list_select_related = ("uye", "magaza", "teslim_takvimi")
    inlines = [SepetKalemiSatiri]
    readonly_fields = ("uye", "oturum_anahtari", "magaza", "teslim_takvimi", "adres",
                       "ara_toplam_gosterim", "olusturuldu", "guncellendi")

    @admin.display(description="sahibi", ordering="uye__ad_soyad")
    def sahip(self, nesne):
        return nesne.uye.ad_soyad if nesne.uye else "ziyaretçi"

    @admin.display(description="ürün")
    def kalem_adedi(self, nesne):
        return nesne.kalem_sayisi

    @admin.display(description="ara toplam")
    def ara_toplam_gosterim(self, nesne):
        return para(nesne.ara_toplam)

    def has_add_permission(self, request):
        return False


# ==========================================================================
# SİPARİŞ
# ==========================================================================
class TeslimGunu(admin.SimpleListFilter):
    """
    "Hangi gün ne çıkacak" süzgeci. Depo listeye teslim gününe göre bakıyor,
    siparişin verildiği güne göre değil. Yalnızca süzgeç: sorgu kuralı aynı.
    """

    title = "teslim günü"
    parameter_name = "teslim"

    def lookups(self, request, model_admin):
        return [("bugun", "Bugün"), ("yarin", "Yarın"), ("hafta", "Bu hafta")]

    def queryset(self, request, sorgu):
        bugun = timezone.localdate()
        deger = self.value()
        if deger == "bugun":
            return sorgu.filter(teslim_takvimi__tarih=bugun)
        if deger == "yarin":
            return sorgu.filter(teslim_takvimi__tarih=bugun + timedelta(days=1))
        if deger == "hafta":
            # Bugünden pazara kadar (Türkiye'de hafta pazartesi başlar).
            pazar = bugun + timedelta(days=6 - bugun.weekday())
            return sorgu.filter(teslim_takvimi__tarih__range=(bugun, pazar))
        return sorgu


class TalepDurumu(admin.SimpleListFilter):
    """
    "Müşteri sorun bildirmiş mi?" süzgeci.

    Açık talebi olan sipariş günün en acil işi: müşteri bekliyor, para kısmen
    iade edilecek olabilir ve o sipariş otomatik onaylanmıyor. Listede
    kaybolmasın diye süzgeçlerin başında.

    `talep` uygulamasını içeri almıyoruz — `siparis` ondan önce geliyor;
    ters yönde içe aktarma döngü yaratır. Ters ilişkiyi adıyla kullanıyoruz.
    """

    title = "müşteri bildirimi"
    parameter_name = "talep"
    ACIK_DURUMLAR = ["acik", "inceleniyor"]

    def lookups(self, request, model_admin):
        return [("acik", "Açık sorun bildirimi var"),
                ("kapali", "Bildirimi karara bağlanmış"),
                ("yok", "Bildirim yok")]

    def queryset(self, request, sorgu):
        deger = self.value()
        if deger == "acik":
            return sorgu.filter(talepler__durum__in=self.ACIK_DURUMLAR).distinct()
        if deger == "kapali":
            return (sorgu.filter(talepler__isnull=False)
                    .exclude(talepler__durum__in=self.ACIK_DURUMLAR).distinct())
        if deger == "yok":
            return sorgu.filter(talepler__isnull=True)
        return sorgu


class SiparisKalemiSatiri(admin.TabularInline):
    """
    Tartım burada girilir. `teslim_miktari` dışındaki alanlar dondurulmuş
    bilgidir — sipariş anındaki ad ve fiyat; değiştirilmemeli.
    """
    model = SiparisKalemi
    extra = 0
    fields = ("urun_adi", "birim_adi", "birim_fiyat_gosterim", "siparis_miktari",
              "teslim_miktari", "durum", "tutar_gosterim", "not_metni")
    readonly_fields = ("urun_adi", "birim_adi", "birim_fiyat_gosterim",
                       "siparis_miktari", "tutar_gosterim")
    can_delete = False

    @admin.display(description="birim fiyat")
    def birim_fiyat_gosterim(self, nesne):
        return para(nesne.birim_fiyat)

    @admin.display(description="tutar")
    def tutar_gosterim(self, nesne):
        if nesne.bulunamadi_mi:
            return format_html('<b style="color:#B23A24">{}</b>', "bulunamadı · 0,00 ₺")
        if nesne.eksik_mi:
            return format_html('<span title="{}">{} <small style="color:#8A5A12">({})</small></span>',
                               "tartı farkı", para(nesne.tutar), para(nesne.fark_tutari))
        return para(nesne.tutar)

    def has_add_permission(self, request, obj=None):
        return False


class PaketSatiri(admin.TabularInline):
    """Mühür numaraları depoda üretilir; panelde yalnızca görünür."""
    model = Paket
    extra = 0
    can_delete = False
    fields = ("muhur_no", "olusturuldu")
    readonly_fields = ("muhur_no", "olusturuldu")
    verbose_name_plural = "paketler (mühür)"

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Siparis)
class SiparisAdmin(MagazaKisitliAdmin, admin.ModelAdmin):
    magaza_yolu = "magaza"

    list_display = ("numara", "uye_adi", "teslim_bilgisi", "kalem_adedi",
                    "toplam_gosterim", "durum", "odeme_durumu", "muhur", "deneme")
    list_filter = (TeslimGunu, TalepDurumu, "durum", "odeme_durumu", "kanal", "test_siparisi",
                   "magaza", "teslim_takvimi__tarih")
    search_fields = ("numara", "uye__ad_soyad", "uye__telefon", "teslim_acik_adres")
    list_select_related = ("uye", "magaza", "teslim_takvimi",
                           "teslim_takvimi__hizmet_mahallesi__mahalle")
    # Tarih şeridi teslim gününe göre: depo "hangi gün ne çıkacak" diye bakıyor.
    date_hierarchy = "teslim_takvimi__tarih"
    inlines = [SiparisKalemiSatiri, PaketSatiri]
    readonly_fields = ("numara", "uye", "magaza", "teslim_takvimi", "kanal",
                       "ara_toplam", "teslimat_ucreti", "toplam", "provizyon_tutari",
                       "test_siparisi", "ozet_kutusu",
                       "kesildi_zamani", "hazirlandi_zamani", "teslim_zamani",
                       "onay_zamani", "olusturuldu", "guncellendi")
    fieldsets = (
        (None, {"fields": ("numara", "ozet_kutusu")}),
        ("Sipariş", {"fields": (("uye", "magaza"), ("teslim_takvimi", "kanal"),
                                ("durum", "odeme_durumu"))}),
        ("Teslimat adresi", {
            "description": "Bu bilgiler sipariş anında kopyalandı; müşteri adresini "
                           "sonradan değiştirse bile sipariş olduğu gibi kalır.",
            "fields": (("teslim_ad_soyad", "teslim_telefon"), "teslim_acik_adres",
                       ("teslim_mahalle", "teslim_ilce", "teslim_il"), "teslim_tarif",
                       ("teslim_enlem", "teslim_boylam")),
        }),
        ("Tutarlar", {"fields": (("ara_toplam", "teslimat_ucreti", "toplam"),
                                 ("provizyon_tutari", "cekilen_tutar"))}),
        ("Notlar", {"fields": ("musteri_notu", "ic_not")}),
        ("Zaman", {"classes": ("collapse",),
                   "fields": (("kesildi_zamani", "hazirlandi_zamani"),
                              ("teslim_zamani", "onay_zamani"),
                              ("olusturuldu", "guncellendi"))}),
    )
    actions = ["yola_cikti_isaretle", "teslim_edildi_isaretle"]

    # -- sütunlar ----------------------------------------------------------
    @admin.display(description="üye", ordering="uye__ad_soyad")
    def uye_adi(self, nesne):
        return nesne.uye.ad_soyad

    @admin.display(description="teslimat", ordering="teslim_takvimi__tarih")
    def teslim_bilgisi(self, nesne):
        if nesne.teslim_takvimi is None:
            return "Kargo"
        t = nesne.teslim_takvimi
        return f"{t.tarih:%d.%m} · {t.hizmet_mahallesi.mahalle.ad}"

    @admin.display(description="ürün")
    def kalem_adedi(self, nesne):
        return nesne.kalemler.count()

    @admin.display(description="toplam", ordering="toplam")
    def toplam_gosterim(self, nesne):
        return para(nesne.toplam)

    @admin.display(description="mühür")
    def muhur(self, nesne):
        # paketler get_queryset'te önceden çekiliyor; satır başına sorgu yok.
        return ", ".join(p.muhur_no for p in nesne.paketler.all()) or "—"

    def get_queryset(self, request):
        # Mağaza kısıtı üst sınıfta (MagazaKisitliAdmin); burada yalnız önden çekme.
        return super().get_queryset(request).prefetch_related("paketler")

    @admin.display(description="deneme", boolean=True, ordering="test_siparisi")
    def deneme(self, nesne):
        return nesne.test_siparisi

    @admin.display(description="özet")
    def ozet_kutusu(self, nesne):
        """Siparişin önemli üç sayısını bir arada gösterir."""
        if nesne.pk is None:
            return "—"
        # Her satır format_html ile kuruluyor: ürün adı müşteriden/panelden gelen
        # metin, doğrudan HTML'e gömülmemeli.
        satirlar = [
            format_html("Bloke edilen: <b>{}</b>", para(nesne.provizyon_tutari)),
            format_html("Çekilecek: <b>{}</b>", para(nesne.toplam)),
        ]
        eksik = nesne.eksik_kalemler
        if eksik:
            satirlar.append(format_html(
                '<span style="color:#8A5A12">Eksik/bulunamayan: {}</span>',
                ", ".join(k.urun_adi for k in eksik)))
        if nesne.test_siparisi:
            satirlar.append(format_html(
                '<span style="color:#D98A2B"><b>{}</b> — {}</span>',
                "DENEME SİPARİŞİ",
                "vitrin test modundayken verildi, raporlara girmez"))
        return format_html_join(mark_safe("<br>"), "{}", ((s,) for s in satirlar))

    # -- işlemler ----------------------------------------------------------
    #
    # "Hazırlandı olarak işaretle" **kaldırıldı.** Bu işlem ham bir `update()`
    # yapıyordu: durumu "hazırlanıyor"a çekiyor, ama tartımı ve — asıl önemlisi —
    # o anda yapılan **çekimi** atlıyordu. Panelden işaretlenen sipariş
    # hazırlanmış görünüyor, parası hiç çekilmemiş oluyordu; kartta yalnızca
    # bloke duruyor ve bir süre sonra kendiliğinden çözülüyor. Yani ürün gider,
    # para gelmez. Hazırlama ve tartım depo ekranının işi (`/depo/`), orada
    # çekim de bildirim de yapılıyor.
    #
    # Aşağıdaki iki işlem elle düzeltme içindir (kurye telefonundan
    # işaretlemeyi unuttu, ekran açılmadı). İkisi de para hareketine
    # dokunmuyor, bu yüzden panelde durmaları güvenli — ama artık müşteriye
    # bildirim de gönderiyorlar, yoksa panelden teslim edilen sipariş sessiz
    # kalıyordu.

    @admin.action(description="Yola çıktı olarak işaretle")
    def yola_cikti_isaretle(self, request, queryset):
        from bildirim.islemler import yola_cikti_bildir

        # Önce listeye alınıyor: toplu `update()` nesne döndürmediği için
        # bildirim gönderilecek siparişler sonradan bulunamaz. (CC aynı
        # tuzağa kurye ekranında rastladı.)
        siparisler = list(queryset.exclude(durum=Siparis.Durum.IPTAL)
                                  .exclude(durum=Siparis.Durum.YOLDA))
        for siparis in siparisler:
            siparis.durum = Siparis.Durum.YOLDA
            siparis.save(update_fields=["durum", "guncellendi"])
            yola_cikti_bildir(siparis)
        self.message_user(
            request, f"{len(siparisler)} sipariş yola çıktı, müşterilere bildirildi.")

    @admin.action(description="Teslim edildi olarak işaretle")
    def teslim_edildi_isaretle(self, request, queryset):
        from bildirim.islemler import teslim_edildi_bildir

        adet = 0
        for siparis in queryset.exclude(durum=Siparis.Durum.IPTAL):
            siparis.teslim_edildi_isaretle()
            teslim_edildi_bildir(siparis)
            adet += 1
        self.message_user(
            request, f"{adet} sipariş teslim edildi, müşterilere bildirildi.")

    def has_add_permission(self, request):
        """Sipariş panelden açılmaz; müşteri verir."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Sipariş silinmez, iptal edilir — geçmiş kaybolmasın."""
        return False
