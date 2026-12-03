"""
Bostanhane — teslim takvimini ileriye doğru tazeler

Bu dosya `core/management/commands/takvim_tazele.py` olarak kaydedilir.

### Niye bu komut yazıldı

3 Aralık 2026'da prova sırasında şu çıktı: müşteri sepete ürün koyuyor, adres
kartında **"Çarşamba teslimatı"** yazıyor, ama altında *"Bu adrese şu an yerel
teslimat yok"* diyor ve sipariş verilemiyor.

Sebep: `TeslimTakvimi` kayıtları **bitmişti.** Takvim `kural_uret` ile 8 hafta
ileriye üretiliyor, ama bunu çalıştıran tek şey panelde elle basılan bir düğme
ve `ornek_veri` komutuydu. Ekim başında üretilen 8 hafta Kasım sonunda doldu;
o günden sonra site sessizce sipariş almayı kesti.

**Sessizce** kelimesi önemli. Hata vermiyor, kayıt düşmüyor, panelde kırmızı bir
şey görünmüyor. Mahalle kuralı yerinde duruyor, adres doğru mahalleye bağlı,
ürünler satışta — yalnızca sipariş verilemiyor. Pilotta bu, farkına varılmadan
geçen bir hafta ve sıfır ciro demek: müşteri "sanırım kapandılar" deyip bir daha
denemez, biz de kimsenin sipariş vermediğini zannederiz.

### Ne yapıyor

Aktif haftalık kuralların hepsi için ileriye dönük takvim üretiyor. `kural_uret`
var olan kayıtlara dokunmuyor, yalnızca eksikleri ekliyor; kesim saati geçmiş
tarihleri hiç üretmiyor. Yani komut kaç kez çalışırsa çalışsın zararsız.

Kesim servisine eklenince (15 dakikada bir) takvim artık kendi kendini sürekli
8 hafta ileride tutuyor. Bir daha bitmez.

### Ufuk uyarısı

Çıktıda **ufuk** yazıyor: en uzak açık günün kaç gün sonrası olduğu. Beklenen
50 günün üzerinde. Bu sayı düşmeye başlarsa (kural pasife alınmış, mahalle
kapatılmış, kapasite sıfırlanmış) kayıtta görünür. 14 günün altına inerse komut
uyarı basıyor — kayıtlara bakan biri fark etsin.
"""

from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone

from core.models import HaftalikTeslimGunu, TeslimTakvimi

UYARI_ESIGI = 14          # gün: ufuk bunun altına inerse uyar


class Command(BaseCommand):
    help = "Haftalık kurallardan ileriye dönük teslim takvimi üretir."
    requires_system_checks = []       # 15 dakikada bir çalışıyor, kayıt temiz kalsın

    def add_arguments(self, ayristirici):
        ayristirici.add_argument(
            "--hafta", type=int, default=8,
            help="Kaç hafta ileriye üretilsin (varsayılan 8).")
        ayristirici.add_argument(
            "--kuru", action="store_true",
            help="Hiçbir şey üretmez, ne üreteceğini yazar.")

    def handle(self, *args, **secenekler):
        hafta = secenekler["hafta"]
        kuru = secenekler["kuru"]
        bugun = timezone.localdate()

        self.stdout.write(
            f"{timezone.localtime():%d.%m.%Y %H.%M} · "
            f"veritabanı: {connection.vendor} · {hafta} hafta ileriye")

        kurallar = (HaftalikTeslimGunu.objects
                    .filter(aktif=True,
                            hizmet_mahallesi__aktif=True,
                            hizmet_mahallesi__magaza__aktif=True)
                    .select_related("hizmet_mahallesi__mahalle",
                                    "hizmet_mahallesi__magaza"))

        if not kurallar:
            # Kural yoksa takvim de olmaz; bu sessiz kalmaması gereken bir durum.
            self.stdout.write(self.style.ERROR(
                "Aktif haftalık teslim kuralı YOK. Hiçbir mahalleye sipariş "
                "verilemez. Panelde CORE → Haftalık teslim günleri'ne bakın."))
            return

        toplam = 0
        for kural in kurallar:
            if kuru:
                # Kuru çalışmada üretmiyoruz; yalnızca kuralı yazıyoruz.
                self.stdout.write(f"  · {kural}")
                continue
            uretilen = TeslimTakvimi.kural_uret(kural, hafta_sayisi=hafta)
            if uretilen:
                toplam += len(uretilen)
                mahalle = kural.hizmet_mahallesi.mahalle.ad
                tarihler = ", ".join(f"{k.tarih:%d.%m}" for k in uretilen[:3])
                devam = "…" if len(uretilen) > 3 else ""
                self.stdout.write(
                    f"  + {mahalle}: {len(uretilen)} gün ({tarihler}{devam})")

        if kuru:
            self.stdout.write(self.style.WARNING(
                f"KURU ÇALIŞMA — {len(kurallar)} kural, hiçbir şey üretilmedi."))
            return

        if toplam:
            self.stdout.write(self.style.SUCCESS(f"Toplam {toplam} yeni gün açıldı."))
        else:
            self.stdout.write("· Takvim zaten dolu, yeni gün gerekmedi.")

        self.ufku_yaz(bugun)

    def ufku_yaz(self, bugun):
        """
        En uzak açık günün kaç gün sonrası olduğunu yazar.

        Takvimin bittiğini fark etmenin en kolay yolu bu sayı. Normalde 50'nin
        üzerinde olmalı; düşüyorsa bir kural pasife alınmış ya da mahalle
        kapatılmış demektir.
        """
        en_uzak = (TeslimTakvimi.objects
                   .filter(durum=TeslimTakvimi.Durum.ACIK, tarih__gte=bugun)
                   .order_by("-tarih").first())
        if en_uzak is None:
            self.stdout.write(self.style.ERROR(
                "UFUK YOK — ileride açık tek bir teslim günü bile kalmadı. "
                "Site şu anda sipariş alamaz."))
            return
        gun = (en_uzak.tarih - bugun).days
        satir = f"Ufuk: {gun} gün ({en_uzak.tarih:%d.%m.%Y})"
        if gun < UYARI_ESIGI:
            self.stdout.write(self.style.ERROR(
                f"{satir} — ÇOK YAKIN. Takvim tükeniyor, kurallara bakın."))
        else:
            self.stdout.write(satir)
