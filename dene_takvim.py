"""Takvim tazeleme: üretim, tekrar çalıştırma, ufuk uyarısı, kuralsız durum.

3 Aralık 2026'da canlıda şu oldu: takvim bitti, site sessizce sipariş almayı
kesti. Bu betik o durumu yeniden üretip düzeltmenin çalıştığını gösteriyor.
"""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()

from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.utils import timezone

from core.models import HaftalikTeslimGunu, Mahalle, TeslimTakvimi

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

def calistir(*argumanlar):
    cikti = StringIO()
    call_command("takvim_tazele", *argumanlar, stdout=cikti)
    return cikti.getvalue()

bugun = timezone.localdate()
ileri = lambda: TeslimTakvimi.objects.filter(
    tarih__gte=bugun, durum=TeslimTakvimi.Durum.ACIK).count()

print("— takvim bittiğinde (3 Aralık'ta canlıda olan)")
# Bugünden sonraki bütün günleri silip o günkü duruma dönüyoruz. Öteki betiklerin
# (dene_odeme, dene_api...) deneme siparişi bağladığı günler silinemiyor (sipariş korumalı);
# onlar iptal ediliyor (bayramda kapatılan gün gibi) — "ileride açık gün yok" durumu yine kuruluyor. Önceden bu satır
# betik başka betiklerden sonra çalışınca ProtectedError ile çöküyordu.
TeslimTakvimi.objects.filter(tarih__gte=bugun, siparisler__isnull=True).delete()
TeslimTakvimi.objects.filter(tarih__gte=bugun).update(durum=TeslimTakvimi.Durum.IPTAL)
kontrol("ileride açık gün kalmadı", ileri() == 0, ileri())
metin = calistir()
kontrol("'UFUK YOK' uyarısı çıkmadı (üretim yapıldı)", "UFUK YOK" not in metin)
kontrol("gün üretildi", ileri() > 0, ileri())
kontrol("çıktıda toplam yazıyor", "yeni gün açıldı" in metin, metin[-200:])

print("— üretilen günler gerçekten sipariş alabilir durumda")
gunler = TeslimTakvimi.objects.filter(
    tarih__gte=bugun, durum=TeslimTakvimi.Durum.ACIK,
    kesim_zamani__gt=timezone.now())
kontrol("kesimi ileride olan gün var", gunler.exists(), gunler.count())
# İptal edilmiş gün sayılmaz: geçmişte kalan iptal bir gün normaldir, hata değil.
kontrol("hiçbir günün kesimi geçmişte değil (iptaller hariç)",
        not TeslimTakvimi.objects.filter(
            tarih__gte=bugun, kesim_zamani__lte=timezone.now())
        .exclude(durum=TeslimTakvimi.Durum.IPTAL).exists())

print("— ekranda takılan mahalle (Yeni · Çarşamba)")
yeni = Mahalle.objects.filter(ad="Yeni").first()
if yeni is None:
    kontrol("Yeni mahallesi örnek veride yok — atlandı", True)
else:
    y = TeslimTakvimi.objects.filter(
        hizmet_mahallesi__mahalle=yeni, tarih__gte=bugun,
        durum=TeslimTakvimi.Durum.ACIK, kesim_zamani__gt=timezone.now())
    kontrol("Yeni mahallesine teslim günü açıldı", y.exists(), y.count())

print("— 15 dakikada bir çalışacak: ikinci çalıştırma zararsız mı")
once = ileri()
metin = calistir()
kontrol("yeni gün üretmedi", ileri() == once, f"{once} → {ileri()}")
kontrol("çıktıda 'zaten dolu' yazıyor", "zaten dolu" in metin, metin[-120:])

print("— kuru çalışma")
once = ileri()
metin = calistir("--kuru")
kontrol("kuru çalışma gün üretmedi", ileri() == once)
kontrol("kuru çıktıda uyarı var", "KURU ÇALIŞMA" in metin)

print("— ufuk uyarısı")
sinir = bugun + timedelta(days=10)
TeslimTakvimi.objects.filter(tarih__gt=sinir, siparisler__isnull=True).delete()
TeslimTakvimi.objects.filter(tarih__gt=sinir).update(durum=TeslimTakvimi.Durum.IPTAL)
metin = calistir("--hafta", "1")
kontrol("ufuk kısalınca uyarı veriyor", "ÇOK YAKIN" in metin, metin[-160:])

print("— hiç aktif kural yoksa")
HaftalikTeslimGunu.objects.update(aktif=False)
metin = calistir()
kontrol("kuralsız durumda uyarı veriyor",
        "Aktif haftalık teslim kuralı YOK" in metin, metin[-160:])
HaftalikTeslimGunu.objects.update(aktif=True)

print("— temizlik: takvim yeniden dolduruluyor")
calistir()
kontrol("takvim yerine geldi", ileri() > 50, ileri())

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} hata")
