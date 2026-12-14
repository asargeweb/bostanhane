"""Kalite turu (11.12): Türkçe hata sayfaları, site simgesi, robots.txt, alım listesi gün gezinmesi."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()
from django.test.utils import setup_test_environment
setup_test_environment()

from datetime import timedelta

from django.test import Client, override_settings

from core.models import TeslimTakvimi
from hesaplar.models import Kullanici, Rol

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

HOST = dict(HTTP_HOST="localhost")

print("— hata sayfaları Türkçe (canlıdaki gibi DEBUG kapalı)")
# Canlıda collectstatic dosya listesini kurulumda üretir; testte düz depolama yeter.
DUZ_DEPO = {"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}
with override_settings(DEBUG=False, ALLOWED_HOSTS=["localhost"], SECURE_SSL_REDIRECT=False, STORAGES=DUZ_DEPO):
    r = Client(raise_request_exception=False).get("/boyle-bir-sayfa-yok/", **HOST)
    m = r.content.decode()
    kontrol("404 kodu", r.status_code == 404, r.status_code)
    kontrol("404 Türkçe, İngilizce 'Not Found' yok", "Sayfa bulunamadı" in m and "Not Found" not in m and 'lang="tr"' in m)
    c = Client(enforce_csrf_checks=True)
    r = c.post("/giris/", {"telefon": "5550000000", "sifre": "x"}, **HOST)
    kontrol("süresi dolan form (CSRF) Türkçe", r.status_code == 403 and "süresi doldu" in r.content.decode()
            and "Forbidden" not in r.content.decode(), r.status_code)
    from django.template.loader import get_template
    for ad in ["400.html", "403.html", "500.html"]:
        kontrol(f"{ad} var ve Türkçe", 'lang="tr"' in get_template(ad).render({}))

print("— simge ve robots.txt")
with override_settings(ALLOWED_HOSTS=["localhost"]):
    c = Client()
    r = c.get("/favicon.ico", **HOST)
    kontrol("favicon.ico simgeye yönlenir", r.status_code == 301 and r["Location"].endswith("/img/simge-192.png"), r.status_code)
    r = c.get("/robots.txt", **HOST)
    m = r.content.decode()
    kontrol("robots.txt düz metin", r.status_code == 200 and r["Content-Type"].startswith("text/plain"))
    kontrol("robots.txt kişisel ekranları kapatır", all(f"Disallow: {y}" in m for y in ["/panel/", "/yonetim/", "/hesabim/", "/depo/", "/kurye/"]))
    for yol in ["/", "/giris/", "/gizlilik/"]:
        kontrol(f"{yol} sayfasında simge bağlantısı", 'rel="icon"' in c.get(yol, **HOST).content.decode())

print("— paylaşım önizlemesi ve açıklama")
with override_settings(ALLOWED_HOSTS=["localhost"]):
    c = Client()
    for yol in ["/", "/giris/", "/gizlilik/"]:
        m = c.get(yol, **HOST).content.decode()
        kontrol(f"{yol} açıklama ve paylaşım etiketleri", '<meta name="description"' in m
                and 'property="og:title"' in m and 'property="og:image" content="http://localhost/static/img/simge-512.png"' in m)
    from katalog.models import MagazaUrun
    uye = Kullanici.objects.filter(rol=Rol.UYE, is_active=True).order_by("-pk").first()
    mu = MagazaUrun.objects.filter(aktif=True).select_related("urun").first()
    if uye and mu:
        c.force_login(uye)
        r = c.get(f"/urun/{mu.urun.slug}/", **HOST)
        kontrol("ürün sayfası paylaşım başlığı ürün adı",
                r.status_code == 200 and f'og:title" content="{mu.urun.ad} · Bostanhane"' in r.content.decode(), r.status_code)

print("— sözleşmede adetli ürün '2,000' değil '2' yazılır")
from decimal import Decimal
from core.templatetags.bostan import miktar
kontrol("miktar süzgeci", miktar(Decimal("2.000"), "kavanoz") == "2 kavanoz" and miktar(Decimal("0.500"), "kg") == "500 g")
sablon = open("templates/yasal/mesafeli_satis.html", encoding="utf-8").read()
kontrol("sözleşme şablonu miktar süzgecini kullanır", "siparis_miktari|miktar:kalem.birim_adi" in sablon)

print("— telefonda dokunma alanı ve okunur rozet (CSS)")
css = open("static/css/site.css", encoding="utf-8").read()
import re
kontrol("bağlantı düğmeleri en az 44 px", re.search(r"\.baglanti\{[^}]*min-height:44px", css) is not None)
kontrol("12 px altı rozet yazısı yok", "font-size:10.5px" not in css and ".durum{font-size:11px" not in css)
kontrol("sözleşme ürün tablosu telefonda sığar", ".yasal table.urunler th,.yasal table.urunler td{padding:6px 5px;font-size:14px}" in css)

print("— güvenlik başlıkları (SUNUCU 11.12)")
import json, logging
with override_settings(ALLOWED_HOSTS=["localhost"]):
    c = Client()
    r = c.get("/giris/", **HOST)
    csp = r.get("Content-Security-Policy-Report-Only", "")
    kontrol("CSP yalnız-rapor başlığı var", "default-src 'self'" in csp and "report-uri /csp-rapor/" in csp, csp[:80])
    kontrol("CSP zorunlu değil (hiçbir şey engellenmez)", "Content-Security-Policy" not in r.headers)
    kontrol("CSP Google yazı tiplerine izin verir", "https://fonts.googleapis.com" in csp and "https://fonts.gstatic.com" in csp)
    pp = r.headers.get("Permissions-Policy", "")
    kontrol("Permissions-Policy başlığı var", "camera=()" in pp and "geolocation=()" in pp and "payment=()" in pp, pp)
    kontrol("başka sitenin çerçevesine giremez", "frame-ancestors 'none'" in csp)
    rapor = {"csp-report": {"document-uri": "https://www.bostanhane.com/hesabim/?telefon=5321112233",
                            "effective-directive": "script-src-elem",
                            "blocked-uri": "https://kotu.example.com/x.js?eposta=a@b.co"}}
    gunluk = logging.getLogger("bostanhane.csp")
    yakalanan = []
    class Tut(logging.Handler):
        def emit(self, k): yakalanan.append(k.getMessage())
    gunluk.addHandler(Tut())
    r = c.post("/csp-rapor/", json.dumps(rapor), content_type="application/csp-report", **HOST)
    kontrol("CSP raporu alınır (204, CSRF istemez)", r.status_code == 204, r.status_code)
    kontrol("günlüğe kural ve sunucu adı yazılır, kişisel veri yazılmaz",
            yakalanan and "kotu.example.com" in yakalanan[-1] and "5321112233" not in yakalanan[-1]
            and "a@b.co" not in yakalanan[-1], yakalanan)
    yakalanan.clear()
    sahte = {"csp-report": {"effective-directive": "script-src\nSAHTE SATIR yonetici girisi",
                            "blocked-uri": "https://a.com\r\nSAHTE", "document-uri": "https://x/\nSAHTE"}}
    c.post("/csp-rapor/", json.dumps(sahte), content_type="application/csp-report", **HOST)
    kontrol("rapordaki satır sonu günlüğe girmez (log injection)",
            yakalanan and "\n" not in yakalanan[-1] and "\r" not in yakalanan[-1] and "yonetici" not in yakalanan[-1], yakalanan)
    kontrol("büyük rapor reddedilir", c.post("/csp-rapor/", "x" * 9000, content_type="application/json", **HOST).status_code == 413)
    kontrol("bozuk rapor 400", c.post("/csp-rapor/", "{bozuk", content_type="application/json", **HOST).status_code == 400)
    kontrol("GET kabul edilmez", c.get("/csp-rapor/", **HOST).status_code == 405)
ayar_metni = open("bostanhane/settings.py", encoding="utf-8").read()
kontrol("HSTS bir yıl", "SECURE_HSTS_SECONDS = 31536000" in ayar_metni)
import PIL
kontrol("Pillow 13 ya da üstü", int(PIL.__version__.split(".")[0]) >= 13, PIL.__version__)

print("— alım listesi: gezinme teslimat olmayan güne gitmez")
from depo.alim import komsu_teslim_gunleri
yonetici = Kullanici.objects.filter(rol=Rol.MAGAZA_YONETICISI, is_active=True, magaza__isnull=False).first()
if not yonetici:
    kontrol("mağaza yöneticisi var (ilk_veri/ornek_hesaplar)", False)
else:
    magaza = yonetici.magaza
    gunler = sorted(set(TeslimTakvimi.objects.filter(hizmet_mahallesi__magaza=magaza)
                        .exclude(durum=TeslimTakvimi.Durum.IPTAL).values_list("tarih", flat=True)))
    kontrol("takvimde en az üç teslim günü", len(gunler) >= 3, len(gunler))
    if len(gunler) >= 3:
        orta = gunler[1]
        onceki, sonraki = komsu_teslim_gunleri(magaza, orta)
        kontrol("önceki/sonraki teslim günü doğru", onceki == gunler[0] and sonraki == gunler[2], (onceki, sonraki))
        # Teslimat olmayan bir gün bul: iki teslim günü arasında boşluk
        bosluk = next((g + timedelta(days=1) for g, s in zip(gunler, gunler[1:]) if (s - g).days > 1), None)
        if bosluk:
            o, s = komsu_teslim_gunleri(magaza, bosluk)
            kontrol("boş günden de komşu teslim günleri bulunur", o in gunler and s in gunler)
        with override_settings(ALLOWED_HOSTS=["localhost"]):
            c = Client(); c.force_login(yonetici)
            r = c.get(f"/depo/alim/{orta.isoformat()}/", **HOST)
            m = r.content.decode()
            kontrol("depo alım sayfası açılır", r.status_code == 200, r.status_code)
            bag = [p for p in m.split('href="') if p.startswith("/depo/alim/20")]
            hedefler = [p.split('"')[0] for p in bag]
            kontrol("gezinme bağlantıları teslim günlerine gider",
                    hedefler and all(c.get(h, **HOST).status_code == 200 for h in hedefler), hedefler)
            r = c.get(f"/panel/alim/?tarih={orta.isoformat()}", **HOST)
            m = r.content.decode()
            kontrol("panel alım sayfası komşu teslim günlerine bağlanır",
                    f"?tarih={gunler[0].isoformat()}" in m and f"?tarih={gunler[2].isoformat()}" in m, r.status_code)
        son_onceki, son_sonraki = komsu_teslim_gunleri(magaza, gunler[-1])
        kontrol("son günden sonra gün yoksa düğme yok (None)", son_sonraki is None)

print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} HATA")
