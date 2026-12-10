"""
Bostanhane — adres yönlendirmeleri

Bu dosya `bostanhane/urls.py` yerine geçer.

Yönetim paneli /admin/ yerine /yonetim/ adresinde. Sebebi güvenlik:
internetteki otomatik saldırı araçları en çok /admin/ adresini dener.
"""

from django.contrib import admin
from django.urls import include, path
from django.http import HttpResponse
from django.views.generic import RedirectView, TemplateView
from django.conf import settings
from django.conf.urls.static import static

from core import views as core_views

urlpatterns = [
    path("", core_views.ana_sayfa, name="ana_sayfa"),
    path("yonetim/", admin.site.urls),
    # Mobil uygulama. Sürüm yolun içinde: mağazadaki eski sürümler aylarca ortalıkta
    # kalıyor, v2 açılınca v1 bozulmadan yaşamaya devam etmeli.
    path("api/v1/", include("api.urls")),
    path("", include("hesaplar.urls")),
    path("", include("katalog.urls")),
    path("", include("siparis.urls")),
    path("", include("depo.urls")),
    path("", include("lojistik.urls")),
    path("", include("panel.urls")),     # telefon paneli /panel/ (talimat 06.12)
    path("", include("bildirim.urls")),  # tarayıcı bildirimi; VAPID boşsa 404 (09.12)
]

# Yasal metinler girişsiz açılır: sözleşmeyi okumak için üye olmak gerekmez.
YASAL_SAYFALAR = [
    ("aydinlatma-metni/", "aydinlatma", "yasal_aydinlatma"),
    ("kullanim-kosullari/", "kullanim", "yasal_kullanim"),
    ("gizlilik-politikasi/", "gizlilik", "yasal_gizlilik"),
    ("on-bilgilendirme-formu/", "on_bilgilendirme", "yasal_on_bilgilendirme"),
    ("mesafeli-satis-sozlesmesi/", "mesafeli_satis", "yasal_mesafeli_satis"),
    ("iptal-ve-iade/", "iade", "yasal_iade"),
]
urlpatterns += [
    path(adres, TemplateView.as_view(template_name=f"yasal/{sablon}.html"), name=ad)
    for adres, sablon, ad in YASAL_SAYFALAR
]

# Mağaza başvurularında verilen kısa adres: aynı sayfa, yönlendirmesiz açılır (talimat 05.12-5 B.6).
urlpatterns += [path("gizlilik/", TemplateView.as_view(template_name="yasal/gizlilik.html"), name="gizlilik_kisa")]

# Tarayıcılar her sayfada /favicon.ico ister; yoksa sunucu günlüğü 404 ile dolar.
# robots.txt: site açılana kadar sayfalar zaten "noindex"; kişisel ekranlar hiç taranmasın.
ROBOTS = (
    "User-agent: *\n"
    "Disallow: /panel/\nDisallow: /yonetim/\nDisallow: /depo/\nDisallow: /kurye/\n"
    "Disallow: /hesabim/\nDisallow: /sepet/\nDisallow: /odeme/\nDisallow: /api/\nDisallow: /bildirim/\n"
)
urlpatterns += [
    path("favicon.ico", RedirectView.as_view(url="/" + settings.STATIC_URL.strip("/") + "/img/simge-192.png", permanent=True)),
    path("robots.txt", lambda request: HttpResponse(ROBOTS, content_type="text/plain; charset=utf-8")),
    path("csp-rapor/", core_views.csp_rapor, name="csp_rapor"),
]

# Geliştirme sırasında ürün görsellerinin görünmesi için
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
