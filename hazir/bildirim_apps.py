"""
Bostanhane — bildirim uygulaması tanımı

Bu dosya `bildirim/apps.py` olarak kaydedilir.
"""

from django.apps import AppConfig


class BildirimConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "bildirim"
    verbose_name = "Giden mesajlar"
