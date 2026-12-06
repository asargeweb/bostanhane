from django.urls import path

from . import views

urlpatterns = [
    path("panel/", views.bugun, name="panel"),
    path("panel/siparisler/", views.siparisler, name="panel_siparisler"),
    path("panel/siparis/<str:numara>/", views.siparis, name="panel_siparis"),
    path("panel/siparis/<str:numara>/durum/", views.siparis_durum, name="panel_siparis_durum"),
    path("panel/urunler/", views.urunler, name="panel_urunler"),
    path("panel/urun/<int:pk>/fiyat/", views.urun_fiyat, name="panel_urun_fiyat"),
    path("panel/urun/<int:pk>/anahtar/", views.urun_anahtar, name="panel_urun_anahtar"),
    path("panel/urun/<int:pk>/stok/", views.urun_stok, name="panel_urun_stok"),
    path("panel/daha/", views.daha, name="panel_daha"),
    path("panel/alim/", views.alim, name="panel_alim"),
    path("panel/kargo/", views.kargo, name="panel_kargo"),
    path("panel/talepler/", views.talepler, name="panel_talepler"),
    path("panel/ozet/", views.ozet, name="panel_ozet"),
    # Service worker /panel/ altından sunulmalı: kapsamı bulunduğu klasör.
    # /static/panel/sw.js olsaydı yalnız /static/panel/'i yönetebilirdi.
    path("panel/sw.js", views.service_worker, name="panel_sw"),
    path("panel/cevrimdisi/", views.cevrimdisi, name="panel_cevrimdisi"),
]
