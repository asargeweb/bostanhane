"""Mobil API adresleri — hepsi `/api/v1/` altında (bostanhane/urls.py)."""

from django.urls import path

from . import views

urlpatterns = [
    # B.2 kimlik
    path("giris/", views.giris, name="api_giris"),
    path("kayit/", views.kayit, name="api_kayit"),
    path("cikis/", views.cikis, name="api_cikis"),
    path("ben/", views.ben, name="api_ben"),
    # B.3 vitrin
    path("vitrin/", views.vitrin, name="api_vitrin"),
    path("urunler/<slug:slug>/", views.urun, name="api_urun"),
    # B.4 sepet
    path("sepet/", views.sepet, name="api_sepet"),
    path("sepet/kalemler/", views.sepet_kalem_ekle, name="api_sepet_kalem_ekle"),
    path("sepet/kalemler/<int:pk>/", views.sepet_kalem, name="api_sepet_kalem"),
    # B.5 sipariş
    path("siparisler/", views.siparisler, name="api_siparisler"),
    path("siparisler/<str:numara>/", views.siparis_detay, name="api_siparis"),
    path("siparisler/<str:numara>/iptal/", views.siparis_iptal, name="api_siparis_iptal"),
    path("siparisler/<str:numara>/teslim-onayi/", views.teslim_onayi, name="api_teslim_onayi"),
    path("siparisler/<str:numara>/talep/", views.talep, name="api_talep"),
]
