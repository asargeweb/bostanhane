"""Panel sadeleştirmesi (talimat 05.12 C): bölüm adları, menü sırası, gizlenen satırlar, yetki kırılmadı mı.
YEREL veritabanında çalıştır, canlıda değil."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()

from django.test.utils import setup_test_environment
setup_test_environment()
from io import StringIO

from django.core.management import call_command
from django.test import Client

from core.models import Magaza
from hesaplar.models import Kullanici, Rol

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

SIFRE = "DenemeSifre!2026"
m = Magaza.objects.get(slug="beysehir")
sa = Kullanici.objects.filter(rol=Rol.SUPER_ADMIN).first()
sa.set_password(SIFRE); sa.save()
my = Kullanici.objects.filter(rol=Rol.MAGAZA_YONETICISI, magaza=m).first()
my.set_password(SIFRE); my.save()

c_sa = Client(); c_sa.login(telefon=sa.telefon, password=SIFRE)
c_my = Client(); c_my.login(telefon=my.telefon, password=SIFRE)

BEKLENEN = ["Siparişler", "Mağaza ve teslimat", "Katalog", "Müşteri bildirimleri",
            "Ödeme", "Giden mesajlar", "Kişiler"]


def menu(istemci):
    y = istemci.get("/yonetim/")
    return y, y.context["app_list"]


def satirlar(app_list):
    return {(b["app_label"], md["object_name"]) for b in app_list for md in b["models"]}


print("— süper admin: yedi bölüm, yeni adlar, işe göre sıra")
y, liste = menu(c_sa)
kontrol("panel ana sayfası 200", y.status_code == 200, y.status_code)
adlar = [b["name"] for b in liste]
kontrol("yedi bölüm, belirtilen sırada", adlar == BEKLENEN, adlar)
for eski in ["Çekirdek", "Talepler", "Bildirimler", "Hesaplar"]:
    kontrol(f"eski ad '{eski}' yok", eski not in adlar)
s = satirlar(liste)
kontrol("Gruplar menüde yok", ("auth", "Group") not in s)
kontrol("Sepetler menüde yok", ("siparis", "Sepet") not in s)
kontrol("Simgeler (uygulama girişi) menüde yok", ("authtoken", "TokenProxy") not in s)
kontrol("süper adminde İller / İlçeler / Mahalleler var",
        {("core", "Il"), ("core", "Ilce"), ("core", "Mahalle")} <= s)
kontrol("süper adminde Birimler var", ("katalog", "Birim") in s)
ilgi = next((md for b in liste for md in b["models"] if md["object_name"] == "IlgiKaydi"), None)
kontrol("'Mahalle talepleri' adıyla görünüyor", ilgi and ilgi["name"] == "Mahalle talepleri",
        ilgi and ilgi["name"])

print("— mağaza yöneticisi: sade menü")
y, liste = menu(c_my)
s = satirlar(liste)
for satir in [("core", "Il"), ("core", "Ilce"), ("core", "Mahalle"), ("katalog", "Birim"),
              ("auth", "Group"), ("siparis", "Sepet")]:
    kontrol(f"{satir[1]} menüde yok", satir not in s)
adlar = [b["name"] for b in liste]
kontrol("bölümler yine işe göre sırada (görünenler)",
        adlar == [a for a in BEKLENEN if a in adlar], adlar)

print("— sadeleştirme yetki kırmadı (403 yok)")
for adres in ["/yonetim/siparis/siparis/", "/yonetim/siparis/siparis/?teslim=bugun",
              "/yonetim/siparis/siparis/?teslim=yarin", "/yonetim/siparis/siparis/?teslim=hafta",
              "/yonetim/katalog/urun/", "/yonetim/katalog/magazaurun/",
              "/yonetim/talep/talep/", "/yonetim/bildirim/bildirim/",
              "/yonetim/hesaplar/adres/", "/yonetim/core/hizmetmahallesi/add/"]:
    r = c_my.get(adres)
    kontrol(f"yönetici {adres} 200", r.status_code == 200, r.status_code)

print("— gizlenen satırlar kayıtlı: adres çalışıyor, arama kutuları bozulmadı (E039)")
for adres in ["/yonetim/auth/group/", "/yonetim/siparis/sepet/", "/yonetim/core/mahalle/",
              "/yonetim/katalog/birim/", "/yonetim/core/ilgikaydi/", "/yonetim/hesaplar/adres/add/",
              "/yonetim/authtoken/tokenproxy/"]:
    r = c_sa.get(adres)
    kontrol(f"süper admin {adres} 200", r.status_code == 200, r.status_code)
r = c_my.get("/yonetim/autocomplete/", {"app_label": "core", "model_name": "hizmetmahallesi",
                                        "field_name": "mahalle", "term": "Müf"})
kontrol("yöneticide mahalle arama kutusu çalışıyor", r.status_code == 200
        and any("Müftü" in x["text"] for x in r.json()["results"]), r.status_code)
cikti = StringIO()
call_command("check", stdout=cikti)
kontrol("manage.py check temiz (E039 yok)", "no issues" in cikti.getvalue(), cikti.getvalue())

print("— sipariş listesi")
r = c_sa.get("/yonetim/siparis/siparis/")
govde = r.content.decode()
kontrol("mühür sütunu var", "column-muhur" in govde)
kontrol("tarih şeridi teslim gününe göre",
        r.context["cl"].date_hierarchy == "teslim_takvimi__tarih", r.context["cl"].date_hierarchy)
kontrol("'teslim günü' süzgeci var", "teslim günü" in govde)

# ==========================================================================
# TELEFON PANELİ /panel/ (talimat 06.12)
# ==========================================================================
from decimal import Decimal

from bildirim.models import Bildirim
from katalog.models import MagazaUrun
from siparis.models import Siparis

print("— /panel/: kim girer, kim 403 alır")
kontrol("girişsiz → giriş sayfasına", Client().get("/panel/").status_code == 302)
r = c_my.get("/panel/")
kontrol("mağaza yöneticisi /panel/ 200", r.status_code == 200, r.status_code)
kontrol("süper admin /panel/ 200", c_sa.get("/panel/").status_code == 200)


def rol_istemcisi(rol):
    # force_login: başka deneme betiklerinin (dene_api) kullandığı hesapların
    # şifresine dokunmuyoruz.
    c = Client(); c.force_login(Kullanici.objects.filter(rol=rol, is_active=True).first())
    return c


for rol, ad in [(Rol.PAKETLEME, "paketleme elemanı"), (Rol.KURYE, "kurye"), (Rol.UYE, "üye")]:
    c = rol_istemcisi(rol)
    for adres in ["/panel/", "/panel/siparisler/", "/panel/urunler/", "/panel/talepler/"]:
        r = c.get(adres)
        kontrol(f"{ad} {adres} 403", r.status_code == 403, r.status_code)

print("— ekranlar açılıyor")
for adres in ["/panel/siparisler/", "/panel/siparisler/?zaman=yarin", "/panel/siparisler/?zaman=hafta",
              "/panel/siparisler/?zaman=tumu&durum=yolda", "/panel/siparisler/?q=BH-",
              "/panel/urunler/", "/panel/urunler/?durum=tukendi", "/panel/daha/", "/panel/alim/",
              "/panel/kargo/", "/panel/talepler/", "/panel/ozet/", "/panel/cevrimdisi/"]:
    r = c_my.get(adres)
    kontrol(f"yönetici {adres} 200", r.status_code == 200, r.status_code)
r = c_my.get("/panel/sw.js")
kontrol("service worker /panel/ altından JS olarak", r.status_code == 200
        and r["Content-Type"].startswith("application/javascript"), r.status_code)
kontrol("service worker veri önbelleklemiyor (sayfa ağdan)", b'mode === "navigate"' in r.content)
kontrol("sayfalar önbelleğe alınmıyor (Cache-Control)", "no-cache" in c_my.get("/panel/")["Cache-Control"]
        or "max-age=0" in c_my.get("/panel/")["Cache-Control"])
r = c_my.get("/panel/")
govde = r.content.decode()
kontrol("manifest ve iPhone etiketleri var", "manifest.json" in govde
        and "apple-touch-icon" in govde and "apple-mobile-web-app-capable" in govde)

print("— mağaza izolasyonu: başka mağazanın siparişi görünmüyor")
s_bey = Siparis.objects.filter(magaza=m).first()
mu_bey = MagazaUrun.objects.filter(magaza=m, fiyat__isnull=False).first()
karaman = Magaza.objects.get(slug="karaman")
asil_magaza = my.magaza
my.magaza = karaman; my.save()
try:
    r = c_my.get(f"/panel/siparis/{s_bey.numara}/")
    kontrol("Karaman yöneticisi Beyşehir siparişini açamıyor (404)", r.status_code == 404, r.status_code)
    r = c_my.get("/panel/siparisler/?zaman=tumu")
    kontrol("Karaman listesinde Beyşehir siparişi yok", f"/panel/siparis/{s_bey.numara}/" not in r.content.decode())
    r = c_my.get(f"/panel/siparisler/?q={s_bey.numara}")
    # Aranan metin sayfada "… için sonuçlar" diye yazıyor; kartın bağlantısına bakıyoruz.
    kontrol("aramada da çıkmıyor", f"/panel/siparis/{s_bey.numara}/" not in r.content.decode())
    eski = mu_bey.fiyat
    r = c_my.post(f"/panel/urun/{mu_bey.pk}/fiyat/", {"fiyat": "1,00"})
    mu_bey.refresh_from_db()
    kontrol("başka mağazanın fiyatı değiştirilemiyor (404)", r.status_code == 404 and mu_bey.fiyat == eski,
            r.status_code)
finally:
    my.magaza = asil_magaza; my.save()
r = c_my.get(f"/panel/siparis/{s_bey.numara}/")
kontrol("kendi mağazasının siparişi açılıyor", r.status_code == 200, r.status_code)

print("— fiyat güncelleme MagazaUrun'a yazıyor")
eski = mu_bey.fiyat
yeni = Decimal("12.50") if eski != Decimal("12.50") else Decimal("13.75")
r = c_my.post(f"/panel/urun/{mu_bey.pk}/fiyat/", {"fiyat": f"{yeni}".replace(".", ",")},
              HTTP_X_REQUESTED_WITH="fetch")
mu_bey.refresh_from_db()
kontrol("fiyat kaydedildi (JSON cevap)", r.status_code == 200 and r.json()["tamam"] and mu_bey.fiyat == yeni,
        (r.status_code, mu_bey.fiyat))
kontrol("cevapta yenilenen kart var", f'id="urun-{mu_bey.pk}"' in r.json()["kart"])
r = c_my.post(f"/panel/urun/{mu_bey.pk}/fiyat/", {"fiyat": "abc"}, HTTP_X_REQUESTED_WITH="fetch")
mu_bey.refresh_from_db()
kontrol("bozuk fiyat reddediliyor, kayıt değişmiyor", r.status_code == 400 and mu_bey.fiyat == yeni)
MagazaUrun.objects.filter(pk=mu_bey.pk).update(fiyat=eski)
durum_once = mu_bey.durum
r = c_my.post(f"/panel/urun/{mu_bey.pk}/anahtar/", {"alan": "tukendi"}, HTTP_X_REQUESTED_WITH="fetch")
mu_bey.refresh_from_db()
kontrol("tükendi anahtarı çalışıyor", mu_bey.durum != durum_once, mu_bey.durum)
MagazaUrun.objects.filter(pk=mu_bey.pk).update(durum=durum_once)

print("— stok: görünüyor, eklenebiliyor (mal kabul defteri)")
from katalog.models import StokHareketi
govde = c_my.get("/panel/urunler/").content.decode()
kontrol("kartta stok satırı var", "stok-sayi" in govde and "/stok/" in govde)
stok_once = mu_bey.stok
son_hareket = StokHareketi.objects.order_by("-pk").values_list("pk", flat=True).first() or 0
ekle = "3" if not mu_bey.urun.birim.kesirli else "2,5"
r = c_my.post(f"/panel/urun/{mu_bey.pk}/stok/", {"miktar": ekle}, HTTP_X_REQUESTED_WITH="fetch")
mu_bey.refresh_from_db()
beklenen = (stok_once or Decimal("0")) + Decimal(ekle.replace(",", "."))
yeni_h = StokHareketi.objects.filter(pk__gt=son_hareket, magaza_urun=mu_bey)
kontrol("stok eklendi ve MagazaUrun'a yazıldı", r.status_code == 200 and mu_bey.stok == beklenen,
        (r.status_code, mu_bey.stok, beklenen))
kontrol("defterde mal kabul hareketi var", yeni_h.filter(tur=StokHareketi.Tur.MAL_KABUL).count() == 1)
kontrol("cevaptaki kart yeni stoğu gösteriyor", "stok-sayi" in r.json()["kart"] and "sınırsız" not in r.json()["kart"])
r = c_my.post(f"/panel/urun/{mu_bey.pk}/stok/", {"miktar": "abc"}, HTTP_X_REQUESTED_WITH="fetch")
kontrol("bozuk miktar reddediliyor", r.status_code == 400)
r = c_my.post(f"/panel/urun/{mu_bey.pk}/stok/", {"miktar": ""}, HTTP_X_REQUESTED_WITH="fetch")
kontrol("boş miktar reddediliyor", r.status_code == 400)
tam = MagazaUrun.objects.filter(magaza=m, urun__birim__kesirli=False).first()
if tam:
    r = c_my.post(f"/panel/urun/{tam.pk}/stok/", {"miktar": "1,5"}, HTTP_X_REQUESTED_WITH="fetch")
    kontrol("kesirli olmayan birime kesirli miktar girilmiyor", r.status_code == 400, r.content[:120])
# yerel veri eski hâline
yeni_h.delete()
MagazaUrun.objects.filter(pk=mu_bey.pk).update(stok=stok_once)
my.magaza = karaman; my.save()
try:
    r = c_my.post(f"/panel/urun/{mu_bey.pk}/stok/", {"miktar": "5"})
    kontrol("başka mağazanın stoğuna eklenemiyor (404)", r.status_code == 404, r.status_code)
finally:
    my.magaza = asil_magaza; my.save()

print("— sipariş durumu: islemler.py üzerinden, bildirim kaydı açılıyor")
s = (Siparis.objects.filter(magaza=m, durum=Siparis.Durum.HAZIRLANIYOR)
     .order_by("-test_siparisi", "-pk").first())
if s is None:
    kontrol("hazırlanmış sipariş bulundu (deneme için)", False, "yerel veride yok")
else:
    # Bildirim istek anahtarıyla bir kez gider; önceki denemenin kaydı varsa
    # yenisi açılmaz. Önceki deneme kayıtlarını görmezden gelmek için sayıyı
    # deneme öncesi en büyük numaraya göre tutuyoruz.
    son_pk = Bildirim.objects.order_by("-pk").values_list("pk", flat=True).first() or 0
    Bildirim.objects.filter(siparis=s, tur=Bildirim.Tur.YOLA_CIKTI).delete()   # yerel deneme kaydı
    r = c_my.post(f"/panel/siparis/{s.numara}/durum/", {"islem": "yola"})
    s.refresh_from_db()
    yeni = Bildirim.objects.filter(siparis=s, tur=Bildirim.Tur.YOLA_CIKTI, pk__gt=son_pk)
    kontrol("yola çıktı: durum yolda", s.durum == Siparis.Durum.YOLDA and r.status_code == 302, s.durum)
    kontrol("bildirim kaydı açıldı (ham güncelleme değil)", yeni.exists(), yeni.count())
    r = c_my.post(f"/panel/siparis/{s.numara}/durum/", {"islem": "yola"})
    s.refresh_from_db()
    kontrol("izin verilmeyen geçiş yapılmıyor (yoldayken tekrar yola)",
            s.durum == Siparis.Durum.YOLDA and yeni.count() == 1)
    Siparis.objects.filter(pk=s.pk).update(durum=Siparis.Durum.HAZIRLANIYOR)   # yerel veri eski hâline
alindi = Siparis.objects.filter(magaza=m, durum=Siparis.Durum.ALINDI).first()
if alindi:
    c_my.post(f"/panel/siparis/{alindi.numara}/durum/", {"islem": "teslim"})
    alindi.refresh_from_db()
    kontrol("hazırlanmamış sipariş telefondan teslim edilemiyor", alindi.durum == Siparis.Durum.ALINDI)

print("— kargo kapalıyken")
r = c_my.get("/panel/kargo/")
kontrol("'Kargo kanalı henüz açık değil' yazıyor", "Kargo kanalı henüz açık değil" in r.content.decode())

print("— para hareketi yok")
govde = c_my.get(f"/panel/siparis/{s_bey.numara}/").content.decode()
kontrol("sipariş ekranında iade/çekim düğmesi yok", "iade et" not in govde.lower() and "çekim yap" not in govde.lower())
kontrol("talepler ekranı masaüstüne yönlendiriyor", "Masaüstü panelinden karara bağlayın"
        in c_my.get("/panel/talepler/").content.decode().replace("masaüstü", "Masaüstü"))

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} HATA")
