"""Tarayıcı bildirimi (Web Push, ORTAK-ALTYAPI 09.12 İş 1). YEREL ya da CI veritabanında çalıştır.

Gerçek push gönderilmez: pywebpush.webpush taklit edilir. Anahtarlar sahte.
"""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()
from django.test.utils import setup_test_environment
setup_test_environment()

import json
from unittest import mock

from django.test import Client, override_settings

from bildirim import push
from bildirim.islemler import gonder
from bildirim.models import Bildirim, PushAbonelik
from hesaplar.models import Kullanici, Rol
from siparis.models import Siparis

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

ACIK = dict(WEB_PUSH_ACIK=True, VAPID_PUBLIC_KEY="BSahteAcikAnahtar", VAPID_PRIVATE_KEY="sahte-gizli",
            VAPID_SUBJECT="mailto:deneme@example.com")
UC = "https://fcm.googleapis.com/fcm/send/deneme-"
siparis = Siparis.objects.filter(uye__isnull=False, uye__is_active=True).order_by("-pk").first()
uye = siparis.uye
kurye = Kullanici.objects.filter(rol=Rol.KURYE, magaza_id=siparis.magaza_id, is_active=True).first()
PushAbonelik.objects.filter(uc_adresi__startswith=UC).delete()

c = Client(); c.force_login(uye)
govde_abone = json.dumps({"endpoint": UC + "1", "keys": {"p256dh": "p" * 20, "auth": "a" * 10}})

print("— kapalıyken (VAPID boş) hiçbir şey görünmez")
with override_settings(WEB_PUSH_ACIK=False):
    kontrol("abone ucu 404", c.post("/bildirim/abone/", govde_abone,
                                    content_type="application/json").status_code == 404)
    kontrol("service worker 404", Client().get("/push-sw.js").status_code == 404)
    kontrol("girişsiz ziyaretçiye de abone ucu 404 (girişe yönlenmez)",
            Client().post("/bildirim/abone/", govde_abone, content_type="application/json").status_code == 404)
    kontrol("Hesabım'da düğme yok", "data-push" not in c.get("/hesabim/").content.decode())
    kontrol("gizlilik metninde bildirim satırı yok",
            "Tarayıcı bildirimleri" not in Client().get("/gizlilik/").content.decode())
    with mock.patch("pywebpush.webpush") as w:
        kontrol("gönderim 0 ve pywebpush çağrılmıyor",
                push.kullanicilara_gonder([uye], "x", "y") == 0 and not w.called)

print("— açıkken")
with override_settings(**ACIK):
    r = Client().get("/push-sw.js")
    sw = r.content.decode()
    kontrol("service worker 200 ve JavaScript", r.status_code == 200
            and r["Content-Type"].startswith("application/javascript"))
    kontrol("service worker sayfa isteklerine karışmıyor (fetch yok)", "\"fetch\"" not in sw and "'fetch'" not in sw)
    r = Client().post("/bildirim/abone/", govde_abone, content_type="application/json")
    kontrol("girişsiz abone olunamaz (girişe yönlenir)", r.status_code == 302)
    kontrol("GET ile abone olunamaz", c.get("/bildirim/abone/").status_code == 405)
    r = c.post("/bildirim/abone/", json.dumps({"endpoint": "http://kotu.example/1",
                                               "keys": {"p256dh": "p", "auth": "a"}}),
               content_type="application/json")
    kontrol("https olmayan uç reddedilir (400)", r.status_code == 400)
    # SSRF: sunucu abonelik adresine istek atar; iç ağ ya da yabancı adres kabul edilmez.
    for kotu in ["https://127.0.0.1/x", "https://10.0.0.5/x", "https://bostanhane-web:8000/x",
                 "https://kotu.example.com/x", "https://fcm.googleapis.com.kotu.example/x",
                 "https://fcm.googleapis.com@kotu.example/x", "https://fcm.googleapis.com:8443/x",
                 "https://kotu.example\\@fcm.googleapis.com/x", "https://kotu.example%2f@fcm.googleapis.com/x",
                 "https://fcm.googleapis.com%2e.kotu.example/x", "https://fcm.googleapis.com /x",
                 "https://fcm.googleapis.com\t.kotu.example/x", "https://FCM.googleapis.com.kotu.example/x"]:
        r = c.post("/bildirim/abone/", json.dumps({"endpoint": kotu, "keys": {"p256dh": "p", "auth": "a"}}),
                   content_type="application/json")
        kontrol(f"yabancı/iç adres reddedilir: {kotu}", r.status_code == 400
                and not PushAbonelik.objects.filter(uc_adresi=kotu).exists(), r.status_code)
    kontrol("bilinen sunucular kabul",
            all(push.uc_adresi_gecerli_mi(u) for u in [
                "https://fcm.googleapis.com/fcm/send/a", "https://updates.push.services.mozilla.com/wpush/v2/a",
                "https://web.push.apple.com/a", "https://wns2-par02p.notify.windows.com/w/?token=a"]))
    for i in range(12):
        push.abone_kaydet(uye, f"{UC}sinir-{i}", "p" * 20, "a" * 10)
    kontrol("kişi başına en çok 10 abonelik", PushAbonelik.objects.filter(kullanici=uye).count() == 10,
            PushAbonelik.objects.filter(kullanici=uye).count())
    kontrol("sınırda en yenisi kalır", PushAbonelik.objects.filter(uc_adresi=f"{UC}sinir-11").exists())
    PushAbonelik.objects.filter(uc_adresi__startswith=UC).delete()
    kontrol("bozuk gövde 400", c.post("/bildirim/abone/", "{", content_type="application/json").status_code == 400)
    r = c.post("/bildirim/abone/", govde_abone, content_type="application/json")
    kontrol("abonelik kaydedildi", r.status_code == 200
            and PushAbonelik.objects.filter(kullanici=uye, uc_adresi=UC + "1").exists())
    sayfa = c.get("/hesabim/").content.decode()
    kontrol("Hesabım'da 'Bildirim al' düğmesi ve açık anahtar var",
            "Bildirim al" in sayfa and "BSahteAcikAnahtar" in sayfa)
    kontrol("gizli anahtar sayfaya sızmıyor", "sahte-gizli" not in sayfa)
    kontrol("gizlilik metninde bildirim satırı var",
            "Tarayıcı bildirimleri" in Client().get("/gizlilik/").content.decode())

    with mock.patch("pywebpush.webpush") as w:
        n = push.siparis_bildir(siparis, Bildirim.Tur.YOLA_CIKTI)
        yuk = json.loads(w.call_args.kwargs["data"]) if w.called else {}
        kontrol("sipariş durumu gönderildi", n == 1 and w.call_count == 1, (n, w.call_count))
        metin = json.dumps(yuk, ensure_ascii=False)
        kontrol("içerikte kişisel veri yok (ad, telefon, adres)",
                uye.ad_soyad not in metin and uye.telefon not in metin
                and (siparis.teslim_telefon or "-") not in metin, metin)
        kontrol("bağlantı sipariş sayfası", yuk.get("url", "").endswith(f"/{siparis.numara}/"), yuk)
        kontrol("gizli anahtar ve konu pywebpush'a gidiyor",
                w.call_args.kwargs["vapid_private_key"] == "sahte-gizli"
                and w.call_args.kwargs["vapid_claims"]["sub"].startswith("mailto:"))

    # Akıştaki gonder(): SMS'in çift gönderim korumasına bağlı, tek kez gider.
    ek = f"push-deneme-{siparis.pk}"
    Bildirim.objects.filter(istek_anahtari__contains=ek).delete()
    with mock.patch("pywebpush.webpush") as w:
        gonder(siparis, Bildirim.Tur.TESLIM_EDILDI, anahtar_eki=ek)
        gonder(siparis, Bildirim.Tur.TESLIM_EDILDI, anahtar_eki=ek)
        kontrol("akıştaki bildirim push'u bir kez gönderir", w.call_count == 1, w.call_count)
    Bildirim.objects.filter(istek_anahtari__contains=ek).delete()

    with mock.patch("pywebpush.webpush") as w:
        n = push.siparis_bildir(siparis, Bildirim.Tur.KESIM_YAKLASTI)
        kontrol("metni olmayan tür gönderilmez", n == 0 and not w.called)

    from pywebpush import WebPushException
    yanit = mock.Mock(status_code=410)
    with mock.patch("pywebpush.webpush", side_effect=WebPushException("gitti", response=yanit)):
        n = push.kullanicilara_gonder([uye], "x", "y")
    kontrol("410 dönen abonelik silinir", n == 0
            and not PushAbonelik.objects.filter(uc_adresi=UC + "1").exists())

    with mock.patch("pywebpush.webpush", side_effect=RuntimeError("ağ yok")):
        push.abone_kaydet(uye, UC + "2", "p" * 20, "a" * 10)
        kontrol("ağ hatası istisna fırlatmaz, abonelik kalır",
                push.kullanicilara_gonder([uye], "x", "y") == 0
                and PushAbonelik.objects.filter(uc_adresi=UC + "2").exists())

    if kurye:
        push.abone_kaydet(kurye, UC + "3", "p" * 20, "a" * 10)
        with mock.patch("pywebpush.webpush") as w:
            n = push.kuryelere_yeni_teslim(siparis)
            uclar = [k.kwargs["subscription_info"]["endpoint"] for k in w.call_args_list]
        kontrol("kuryeye 'yeni teslim' gider, müşteriye gitmez",
                n == 1 and uclar == [UC + "3"], uclar)
        kk = Client(); kk.force_login(kurye)
        kontrol("kurye ana sayfasında düğme var", "Bildirim al" in kk.get("/kurye/").content.decode())
    else:
        kontrol("mağazada kurye var", False)

    r = c.post("/bildirim/birak/", json.dumps({"endpoint": UC + "2"}), content_type="application/json")
    kontrol("abonelik bırakılır", r.status_code == 200
            and not PushAbonelik.objects.filter(uc_adresi=UC + "2").exists())

PushAbonelik.objects.filter(uc_adresi__startswith=UC).delete()
print()
print("SONUÇ: hepsi geçti" if hata == 0 else f"SONUÇ: {hata} HATA")
