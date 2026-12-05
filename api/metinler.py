"""
Uygulamada görünen ama veritabanında durmayan metinler.

Uygulamaya metin gömülmüyor: mağazadaki eski sürümler aylarca ortalıkta kalıyor;
"kesildi" yerine başka bir şey yazmak istediğimizde yeni sürüm çıkarmadan buradan
değişsin.
"""

from siparis.models import Siparis

# -- tazelik rozeti ---------------------------------------------------------
# Birimin adına göre (küçük harfe çevrilmiş). Listede olmayan birim "hazırlanır".
TAZELIK_BIRIME_GORE = {
    "litre": "O sabah sağılır",
    "adet": "O sabah toplanır",
    "viyol": "O sabah toplanır",
}
TAZELIK_VARSAYILAN = "O sabah hazırlanır"


def tazelik_metni(urun):
    """Taze olmayan üründe boş. Taze üründe birime göre rozet cümlesi."""
    if not urun.taze_mi:
        return ""
    birim = (urun.birim.ad or "").replace("I", "ı").replace("İ", "i").lower()
    return TAZELIK_BIRIME_GORE.get(birim, TAZELIK_VARSAYILAN)


# -- sipariş durum çizgisi ----------------------------------------------------
# (durum, başlık, zaman alanı). Sıra müşterinin gördüğü sıra.
# "Yolda"nın zaman alanı yok: modelde yola çıkış saati tutulmuyor.
ADIMLAR = [
    (Siparis.Durum.ALINDI, "Siparişiniz alındı", "olusturuldu"),
    (Siparis.Durum.KESILDI, "Sipariş saati kapandı, ürünleriniz teslim sabahı hazırlanacak", "kesildi_zamani"),
    (Siparis.Durum.HAZIRLANIYOR, "Ürünleriniz tartıldı ve paketlendi", "hazirlandi_zamani"),
    (Siparis.Durum.YOLDA, "Kuryemiz yolda", None),
    (Siparis.Durum.TESLIM_EDILDI, "Teslim edildi", "teslim_zamani"),
]
IPTAL_BASLIGI = "Sipariş iptal edildi"
EDILEMEDI_BASLIGI = "Teslim edilemedi, paketiniz depomuzda"


def durum_adimlari(siparis):
    """
    Detay ekranındaki zaman çizgisi.
    İptal edilen siparişte çizgi "alındı → iptal" diye kısalır; yarım kalan adımlar
    gösterilmez, müşteriyi "kurye gelecek mi" diye düşündürmesin.
    """
    if siparis.durum == Siparis.Durum.IPTAL:
        return [
            {"ad": "alindi", "baslik": ADIMLAR[0][1], "zaman": siparis.olusturuldu,
             "tamam": True},
            {"ad": "iptal", "baslik": IPTAL_BASLIGI, "zaman": siparis.guncellendi,
             "tamam": True},
        ]
    if siparis.durum == Siparis.Durum.TESLIM_EDILEMEDI:
        # Yola çıkana kadar her adım tamam; "teslim edildi" yerine "teslim edilemedi".
        adimlar = [{"ad": str(d), "baslik": b, "zaman": getattr(siparis, a) if a else None,
                    "tamam": True} for d, b, a in ADIMLAR[:-1]]
        adimlar.append({"ad": "teslim_edilemedi", "baslik": EDILEMEDI_BASLIGI,
                        "zaman": siparis.teslim_edilemedi_zamani, "tamam": True})
        return adimlar
    sira = [a[0] for a in ADIMLAR]
    simdiki = sira.index(siparis.durum)
    adimlar = []
    for i, (durum, baslik, alan) in enumerate(ADIMLAR):
        adimlar.append({
            "ad": str(durum),
            "baslik": baslik,
            "zaman": getattr(siparis, alan) if alan else None,
            "tamam": i <= simdiki,
        })
    return adimlar
