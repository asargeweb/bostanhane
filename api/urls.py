"""Mobil API adresleri — hepsi `/api/v1/` altında (bostanhane/urls.py)."""

from django.urls import path

from . import views

urlpatterns = [
    # B.2 kimlik
    path("giris/", views.giris, name="api_giris"),
    path("kayit/", views.kayit, name="api_kayit"),
    path("cikis/", views.cikis, name="api_cikis"),
    path("ben/", views.ben, name="api_ben"),
    path("sifre/", views.sifre_degistir, name="api_sifre"),
    path("hesap-sil/", views.hesap_sil, name="api_hesap_sil"),
    path("adresler/", views.adresler, name="api_adresler"),
    path("adresler/<int:pk>/", views.adres, name="api_adres"),
    path("adresler/<int:pk>/varsayilan/", views.adres_varsayilan, name="api_adres_varsayilan"),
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
    # B.7 hizmet alanı (girişsiz)
    path("hizmet-alani/", views.hizmet_alani, name="api_hizmet_alani"),
    # kayıt ve mahalle talebi (girişsiz)
    path("cografya/", views.cografya, name="api_cografya"),
    path("mahalle-talebi/", views.mahalle_talebi, name="api_mahalle_talebi"),
    # B.6 kurye
    path("kurye/bugun/", views.kurye_bugun, name="api_kurye_bugun"),
    path("kurye/rota/<int:takvim_id>/", views.kurye_rota, name="api_kurye_rota"),
    path("kurye/rota/<int:takvim_id>/yola-cik/", views.kurye_yola_cik, name="api_kurye_yola_cik"),
    path("kurye/teslim/<str:numara>/", views.kurye_teslim, name="api_kurye_teslim"),
    path("kurye/teslim/<str:numara>/ulasilamadi/", views.kurye_ulasilamadi,
         name="api_kurye_ulasilamadi"),
]
