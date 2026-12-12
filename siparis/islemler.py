"""
Sipariş akışının ortak adımları: sipariş verme ve müşteri iptali.

Bu adımlar önce web görünümlerinin (`siparis/views.py`, `hesaplar/views.py`) içindeydi.
Mobil API geldiğinde aynı akışı ikinci kez yazmamak için buraya taşındı: web de API de
bu işlevleri çağırıyor. Sıra kuralları (provizyondan sonra bildirim, bloke çözüldükten
sonra iptal mesajı) tek yerde dursun — "web'de böyle, uygulamada şöyle" hatası çıkmasın.

İşlevler mesaj kutusu ya da HTTP bilmiyor; sonucu döndürüyor, ekranı çağıran kuruyor.
"""

import secrets

from django.core.exceptions import ValidationError
from django.db import transaction

from bildirim.islemler import (siparis_alindi_bildir, siparis_iptal_bildir,
                               teslim_edildi_bildir, yola_cikti_bildir)
from odeme.islemler import bloke_coz, provizyon_al

from .models import Siparis


class OdemeAlinamadi(Exception):
    """
    Provizyon alınamadı. Sipariş iptal edildi, ürünler sepete geri kondu.
    `mesaj` sağlayıcının (bankanın) söylediği; müşteriye gösterilebilir.
    """

    def __init__(self, mesaj, siparis=None):
        super().__init__(mesaj)
        self.mesaj = mesaj
        self.siparis = siparis


def teslim_kodu_uret():
    """Tahmin edilemeyen kısa kod (16 karakter). Çakışma neredeyse imkânsız ama denetleniyor."""
    while True:
        kod = secrets.token_urlsafe(12)
        if not Siparis.objects.filter(teslim_kodu=kod).exists():
            return kod


def siparis_ver(sepet, kullanici):
    """
    Sepeti siparişe çevirir, karttan provizyon alır, müşteriye "alındı" der.

    Döner: (siparis, provizyon_islemi).
    Hatalar:
      ValidationError  → sepet hazır değil (sebep modelden gelir, müşteriye gösterilebilir)
      OdemeAlinamadi   → bloke alınamadı; sipariş açılmış sayılmaz

    Provizyon alınamazsa sipariş iptal edilir (stok geri döner) ve ürünler sepete geri
    konur — müşteri sepetini yeniden kurmak zorunda kalmasın.
    """
    siparis = sepet.siparise_cevir(kullanici=kullanici)

    try:
        provizyon = provizyon_al(siparis, kullanici=kullanici)
        hata = "" if provizyon.basarili_mi else (provizyon.hata_mesaji or "banka onay vermedi")
    except ValidationError as e:
        hata = " ".join(e.messages)
    if hata:
        siparis.iptal_et(kullanici=kullanici, sebep=f"Provizyon alınamadı: {hata}")
        sepete_geri_koy(sepet, siparis)
        raise OdemeAlinamadi(hata, siparis)

    # Kod sipariş kesinleşince, yani bloke alındıktan sonra: provizyonu reddedilen
    # siparişin kapıda okutulacak bir kodu olmamalı.
    siparis.teslim_kodu = teslim_kodu_uret()
    siparis.save(update_fields=["teslim_kodu", "guncellendi"])

    # Provizyondan sonra: bloke alınamayan sipariş iptal ediliyor, ona "alındı" denmemeli.
    transaction.on_commit(lambda: siparis_alindi_bildir(siparis))
    return siparis, provizyon


def sepete_geri_koy(sepet, siparis):
    """Ödemesi alınamayan siparişin ürünlerini ve teslim gününü sepete geri koyar."""
    for kalem in siparis.kalemler.select_related("magaza_urun"):
        try:
            sepet.ekle(kalem.magaza_urun, kalem.siparis_miktari)
        except ValidationError:
            pass                       # bu arada satıştan kalkmış olabilir; sepet ekranı söyler
    if siparis.teslim_takvimi_id:
        sepet.teslim_takvimi_id = siparis.teslim_takvimi_id
        sepet.save(update_fields=["teslim_takvimi", "guncellendi"])


def musteri_iptal(siparis, kullanici):
    """
    Müşterinin kendi siparişini iptal etmesi: iptal → bloke çözme → iptal mesajı.

    Döner: (bloke_cozumu, uyari). `bloke_cozumu` başarılı OdemeIslemi ya da None;
    `uyari` bloke çözülemediyse müşteriye söylenecek metin, yoksa boş.
    İptal edilemiyorsa (kesim geçti, teslim edildi) ValidationError.
    """
    siparis.iptal_et(kullanici=kullanici, sebep="Müşteri iptal etti")
    cozum, uyari = None, ""
    try:
        cozum = bloke_coz(siparis, kullanici=kullanici, sebep="Müşteri iptal etti")
    except ValidationError as hata:
        uyari = "Karttaki bloke çözülemedi: " + " ".join(hata.messages)
    # Bloke çözme denendikten sonra. Provizyon alınamayınca yapılan iptal buradan
    # geçmiyor — o sipariş hiç "alındı" denmeden kapandı, ona iptal mesajı gitmemeli.
    siparis_iptal_bildir(siparis)
    return cozum, uyari


# ==========================================================================
# ELLE DURUM DÜZELTME — yönetim paneli (/yonetim/) ve telefon paneli (/panel/)
# ==========================================================================
# İkisi de önce `SiparisAdmin` işlemlerinin içindeydi; telefon paneli gelince
# buraya taşındı (talimat 06.12 §0: kural iki kez yazılmaz). İkisi de para
# hareketine dokunmuyor ve müşteriye bildirim gönderiyor — ham `update()` yok,
# yoksa sipariş sessizce ilerlerdi.

def yola_cikti_yap(siparis):
    """Siparişi "yolda"ya çeker ve müşteriye haber verir. Geçiş yoksa False."""
    if siparis.durum in (Siparis.Durum.IPTAL, Siparis.Durum.YOLDA):
        return False
    siparis.durum = Siparis.Durum.YOLDA
    siparis.save(update_fields=["durum", "guncellendi"])
    yola_cikti_bildir(siparis)
    return True


def teslim_edildi_yap(siparis):
    """Siparişi teslim edildi işaretler ve müşteriye haber verir. Geçiş yoksa False."""
    # Zaten teslim edilmiş sipariş yeniden işaretlenirse müşteriye ikinci SMS gidiyor,
    # teslim zamanı ve onunla otomatik onay saati sıfırlanıyordu (12.12). Durum
    # kilitli okunur: panelde iki kez dokunma da aynı sonucu vermesin.
    with transaction.atomic():
        siparis.durum = (Siparis.objects.select_for_update()
                         .values_list("durum", flat=True).get(pk=siparis.pk))
        if siparis.durum in (Siparis.Durum.IPTAL, Siparis.Durum.TESLIM_EDILDI):
            return False
        siparis.teslim_edildi_isaretle()
    teslim_edildi_bildir(siparis)
    return True
