"""
Kurye akışının ortak adımları: rota görünürlüğü, yola çıkma, teslim, ulaşılamadı,
durak sırası.

Önce `lojistik/views.py`'nin içindeydi; mobil API geldiğinde aynı işi ikinci kez
yazmamak için buraya taşındı. Web kurye ekranı da API de bu işlevleri çağırıyor.
"""

import math
import secrets

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from bildirim.islemler import teslim_edildi_bildir, ulasilamadi_bildir, yola_cikti_bildir
from core.models import TeslimTakvimi
from siparis.models import Siparis

# Kuryenin işi bu iki durumda: paketlendi (yola çıkmayı bekliyor) ya da yolda.
# KESILDI olan henüz toplanmadı, kuryeye gösterilmez.
TESLIM_EDILECEK = [Siparis.Durum.HAZIRLANIYOR, Siparis.Durum.YOLDA]
ULASILAMADI = "ulaşılamadı"

# Kurye "ulaşılamadı" derken bu dördünden birini seçer; açık metin kutusu yok
# (talimat 05.12 (2) §1). Anahtar uygulamadan ve web formundan gelir.
ULASILAMADI_SEBEPLERI = {
    "kapi": "Kapı açılmadı",
    "adres": "Adres bulunamadı",
    "telefon": "Telefon cevapsız",
    "kabul": "Müşteri kabul etmedi",
}


def gorulebilen_rotalar(kullanici, magaza):
    """Bu kişinin görebileceği rotalar: kendi mağazası + atama kuralı (modelde)."""
    sorgu = TeslimTakvimi.objects.filter(hizmet_mahallesi__magaza=magaza)
    return TeslimTakvimi.kuryenin_rotalari(kullanici, sorgu)


def bugunun_rotalari(kullanici, magaza):
    """Bugünün teslimatları, mahalle başına kaç paket — güzergâh sırasıyla."""
    return (gorulebilen_rotalar(kullanici, magaza)
            .filter(tarih=timezone.localdate())
            .select_related("hizmet_mahallesi__mahalle", "kurye")
            .annotate(
                bekleyen=Count("siparisler", filter=Q(siparisler__durum__in=TESLIM_EDILECEK)),
                teslim=Count("siparisler", filter=Q(siparisler__durum=Siparis.Durum.TESLIM_EDILDI)),
                toplanmadi=Count("siparisler", filter=Q(siparisler__durum__in=[
                    Siparis.Durum.ALINDI, Siparis.Durum.KESILDI])))
            .filter(Q(bekleyen__gt=0) | Q(teslim__gt=0) | Q(toplanmadi__gt=0))
            .order_by("hizmet_mahallesi__sira"))


def rota_siparisleri(takvim):
    """Rotadaki teslime hazır, yoldaki ve teslim edilmiş siparişler; `paket` sayısıyla."""
    return (takvim.siparisler
            .filter(durum__in=TESLIM_EDILECEK + [Siparis.Durum.TESLIM_EDILDI])
            .annotate(paket=Count("kalemler", filter=~Q(kalemler__teslim_miktari=0)))
            .order_by("olusturuldu"))


def ulasilamadi_mi(siparis):
    # Sayaçtan önceki kayıtlarda yalnızca iç not vardı; ikisine de bakılıyor.
    return siparis.ulasilamadi_sayisi > 0 or ULASILAMADI in (siparis.ic_not or "")


def harita_sorgusu(siparis):
    """Navigasyona verilecek hedef: iğne varsa koordinat, yoksa açık adres. Web ve uygulama aynısını kullanır."""
    if siparis.teslim_enlem is not None and siparis.teslim_boylam is not None:
        return f"{siparis.teslim_enlem},{siparis.teslim_boylam}"
    return (f"{siparis.teslim_acik_adres}, {siparis.teslim_mahalle} Mahallesi, "
            f"{siparis.teslim_ilce}, {siparis.teslim_il}")


def dunden_kalanlar(kullanici, magaza):
    """
    Teslim günü geçmiş ama hâlâ "Paketlendi" ya da "Yolda" duran siparişler.
    Kuryenin "Bugün" ekranında en üstte durur; sessizce listeden düşmesin.
    "Teslim edilemedi" buraya girmez: o sipariş kapanmış sayılır.
    """
    return (Siparis.objects
            .filter(magaza=magaza, durum__in=TESLIM_EDILECEK,
                    teslim_takvimi__in=gorulebilen_rotalar(kullanici, magaza),
                    teslim_takvimi__tarih__lt=timezone.localdate())
            .select_related("teslim_takvimi__hizmet_mahallesi__mahalle")
            .order_by("teslim_takvimi__tarih", "olusturuldu"))


def yola_cikar(takvim):
    """Paketlenmiş siparişleri YOLDA yapar, müşteriye haber verir. Yola çıkanları döner."""
    # Hangi siparişlerin yola çıktığını güncellemeden önce alıyoruz: toplu güncelleme
    # nesne döndürmüyor, mesaj da yalnızca bu turda yola çıkanlara gitmeli.
    yola_cikanlar = list(takvim.siparisler.filter(durum=Siparis.Durum.HAZIRLANIYOR))
    Siparis.objects.filter(pk__in=[s.pk for s in yola_cikanlar]).update(
        durum=Siparis.Durum.YOLDA, guncellendi=timezone.now())
    for siparis in yola_cikanlar:
        siparis.durum = Siparis.Durum.YOLDA
        yola_cikti_bildir(siparis)
    return yola_cikanlar


def teslim_kaydet(siparis, teslim_kodu=None):
    """
    Kapıda teslim. Teslime açık değilse ya da gelen kod tutmuyorsa ValidationError.

    Kod zorunlu değil. Gelmezse teslim yine kaydedilir; müşteri onayı ya da 24 saatlik
    otomatik onay beklenir. Gelir ve tutarsa müşteri kapıda kodunu okutmuş demektir:
    teslim o anda kesinleşir (`onay_zamani` yazılır), otomatik onay ona dokunmaz.
    """
    kodla = teslim_kodu not in (None, "")
    with transaction.atomic():
        # Satır kilitli yeniden okunur: kurye "teslim edildi"ye iki kez hızlı dokunursa
        # ikinci istek birincinin bitmesini bekler, durumu TESLIM_EDILDI görür; ikinci
        # SMS gitmez, teslim zamanı (otomatik onay saati buna bağlı) ezilmez (12.12).
        siparis.durum = (Siparis.objects.select_for_update()
                         .values_list("durum", flat=True).get(pk=siparis.pk))
        if siparis.durum not in TESLIM_EDILECEK:
            raise ValidationError(f"Bu sipariş teslime açık değil ({siparis.get_durum_display()}).")
        if kodla and not (siparis.teslim_kodu
                          and secrets.compare_digest(str(teslim_kodu), siparis.teslim_kodu)):
            # Tutmayan kodla teslim kaydedilmez: yanlış kapı ya da yanlış paket olabilir.
            raise ValidationError("Teslim kodu bu siparişe ait değil.")
        # Durum ve teslim zamanı birlikte modelde ayarlanıyor; otomatik onay süresi buna bağlı.
        siparis.teslim_edildi_isaretle()
        if kodla:
            siparis.kodla_onaylandi = True
            siparis.onay_zamani = siparis.teslim_zamani
            siparis.save(update_fields=["kodla_onaylandi", "onay_zamani", "guncellendi"])
    teslim_edildi_bildir(siparis)
    return siparis


def ulasilamadi_yaz(siparis, kullanici, sebep):
    """
    Kapıda teslim edilemedi (talimat 05.12 (2) §1, Ersin'in kararı).

    - Birinci kez: sipariş YOLDA kalır, rotanın sonuna gider ("2. deneme"); kurye
      rotayı bitirince bir daha dener. Müşteriye "bugün tekrar geleceğiz" gider.
    - İkinci kez: TESLIM_EDILEMEDI. Rotadan düşer, paket depoya döner. Müşteriye
      "paketiniz depomuzda" gider.

    Paraya dokunulmaz: tutar depoda "hazır" denirken çekildi, çekili kalır. Müşteri
    haklıysa mevcut "sorun bildir" (talep) akışını kullanır, kararı yönetici verir.
    İç nota saat, sebep ve kuryenin adı yazılır.
    """
    if siparis.durum not in TESLIM_EDILECEK:
        raise ValidationError("Bu sipariş teslime açık değil.")
    if sebep not in ULASILAMADI_SEBEPLERI:
        raise ValidationError("Neden ulaşılamadığını seçin.")
    simdi = timezone.now()
    saat = timezone.localtime(simdi).strftime("%d.%m %H.%M")
    siparis.ulasilamadi_sayisi += 1
    siparis.ic_not = (f"{siparis.ic_not}\n{saat} — {ULASILAMADI}: {ULASILAMADI_SEBEPLERI[sebep]} "
                      f"(kurye: {kullanici.ad_soyad})").strip()
    alanlar = ["durum", "ic_not", "ulasilamadi_sayisi", "guncellendi"]
    if siparis.ulasilamadi_sayisi >= 2:
        siparis.durum = Siparis.Durum.TESLIM_EDILEMEDI
        siparis.teslim_edilemedi_zamani = simdi
        alanlar.append("teslim_edilemedi_zamani")
    else:
        siparis.durum = Siparis.Durum.YOLDA
    siparis.save(update_fields=alanlar)
    ulasilamadi_bildir(siparis, min(siparis.ulasilamadi_sayisi, 2))
    return siparis


# -- durak sırası -----------------------------------------------------------------
def _uzaklik(a, b):
    """İki koordinat arası yaklaşık uzaklık (km). Kasaba ölçeğinde düz hesap yeterli."""
    enlem = math.radians((a[0] + b[0]) / 2)
    dx = (b[1] - a[1]) * 111.32 * math.cos(enlem)
    dy = (b[0] - a[0]) * 110.57
    return math.hypot(dx, dy)


def duraklari_sirala(siparisler, magaza):
    """
    Teslim edilecek durakların sırası. Döner: (sıralı liste, kaynak).

    Web kurye ekranı, API ve mobil kurye ekranı bu tek işlevle sıralar — kurye aynı
    rotayı iki ekranda farklı sırada görmesin.

    Koordinatı olanlar: mağazadan başlayıp her adımda en yakın durak (açgözlü).
    12 durakta harita servisine ya da rota kütüphanesine değmez. Mağazanın
    koordinatı yoksa ilk koordinatlı duraktan başlanır.
    Koordinatı olmayanlar sona, oluşturulma sırasıyla. Sonra "2. deneme"ler
    (bir kez ulaşılamayan), en sonda teslim edilmişler.
    `kaynak`: en az bir durak koordinatla sıralandıysa "koordinat", yoksa "elle" —
    uygulamadaki "adrese göre sıralandı" rozeti dürüst olsun.
    """
    biten = [s for s in siparisler if s.durum == Siparis.Durum.TESLIM_EDILDI]
    # Bir kez ulaşılamayan "2. deneme" rotanın sonuna: kurye önce öteki kapıları bitirir.
    ikinci = [s for s in siparisler if s.durum != Siparis.Durum.TESLIM_EDILDI
              and s.ulasilamadi_sayisi > 0]
    bekleyen = [s for s in siparisler if s.durum != Siparis.Durum.TESLIM_EDILDI
                and s.ulasilamadi_sayisi == 0]
    konumlu = [s for s in bekleyen if s.teslim_enlem is not None and s.teslim_boylam is not None]
    konumsuz = [s for s in bekleyen if s not in konumlu]

    sirali = []
    if konumlu:
        if magaza.enlem is not None and magaza.boylam is not None:
            nokta = (float(magaza.enlem), float(magaza.boylam))
        else:
            nokta = (float(konumlu[0].teslim_enlem), float(konumlu[0].teslim_boylam))
        kalan = list(konumlu)
        while kalan:
            en_yakin = min(kalan, key=lambda s: _uzaklik(
                nokta, (float(s.teslim_enlem), float(s.teslim_boylam))))
            sirali.append(en_yakin)
            kalan.remove(en_yakin)
            nokta = (float(en_yakin.teslim_enlem), float(en_yakin.teslim_boylam))
    kaynak = "koordinat" if konumlu else "elle"
    return sirali + konumsuz + ikinci + biten, kaynak
