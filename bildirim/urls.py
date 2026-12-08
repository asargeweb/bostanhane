from django.urls import path

from . import views

urlpatterns = [
    path("bildirim/abone/", views.abone_ol, name="push_abone"),
    path("bildirim/birak/", views.abonelik_birak, name="push_birak"),
    path("push-sw.js", views.service_worker, name="push_sw"),
]
