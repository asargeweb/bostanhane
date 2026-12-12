"""
Giriş deneme sınırı (12.12 gece turu, SUNUCU onayı): web, mobil API ve /yonetim/
girişinde numara başına 15 dakikada 5 başarısız deneme, IP başına dakikada 20 deneme.
"""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bostanhane.settings")
django.setup()
from django.test.utils import setup_test_environment
setup_test_environment()

import time

from django.core.cache import caches
from django.core.management import call_command
from django.db import connection
from django.test import Client, override_settings

from hesaplar import giris_siniri
from hesaplar.models import Kullanici, Rol

hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(f"  {'OK  ' if kosul else 'HATA'} {ad} {'' if kosul else ek}")
    if not kosul: hata += 1

call_command("createcachetable", verbosity=0)
caches["giris"].clear()

SIFRE = "Deneme-Sifre-2026!"
def deneme_uyesi(telefon, **ek):
    k, _ = Kullanici.objects.get_or_create(telefon=telefon, defaults={"ad_soyad": "Sınır Deneme", "rol": Rol.UYE, **ek})
    for alan, deger in ek.items(): setattr(k, alan, deger)
    k.is_active = True; k.set_password(SIFRE); k.save()
    return k

uye = deneme_uyesi("5550007711")
uye2 = deneme_uyesi("5550007722")
admin = deneme_uyesi("5550007733", rol=Rol.SUPER_ADMIN) if hasattr(Rol, "SUPER_ADMIN") else None
if admin is not None:
    admin.is_superuser = True; admin.is_staff = True; admin.save()

# Canlıda Django'ya Caddy'nin adresi değil Docker ağ geçidi gelir (SUNUCU, 12.12).
VEKIL = "172.18.0.1"
ip_sira = iter(range(1, 250))
def yeni_ip():
    return f"45.67.89.{next(ip_sira)}"

def web(telefon, sifre, ip):
    c = Client(REMOTE_ADDR=VEKIL, HTTP_X_FORWARDED_FOR=ip)
    r = c.post("/giris/", {"telefon": telefon, "sifre": sifre}, HTTP_HOST="localhost")
    return r, ("_auth_user_id" in c.session)

def api(telefon, sifre, ip):
    c = Client(REMOTE_ADDR=VEKIL, HTTP_X_FORWARDED_FOR=ip)
    return c.post("/api/v1/giris/", {"telefon": telefon, "sifre": sifre},
                  content_type="application/json", HTTP_HOST="localhost")

with override_settings(ALLOWED_HOSTS=["localhost"]):
    print("— web: aynı numaraya aynı IP'den 5 deneme")
    ip = yeni_ip()
    for i in range(5):
        r, girdi = web(uye.telefon, "yanlis-sifre", ip)
    metin = r.content.decode()
    kontrol("5. yanlış denemede hâlâ 'şifre hatalı'", "hatalı" in metin and giris_siniri.SINIR_METNI not in metin)
    r, girdi = web(uye.telefon, SIFRE, ip)
    kontrol("6. denemede aynı IP'den doğru şifre de beklemeye takılır",
            not girdi and giris_siniri.SINIR_METNI in r.content.decode(), r.status_code)
    r, girdi = web("0555 000 77 11", SIFRE, ip)
    kontrol("numaranın yazım biçimi sınırı aşmaz (0555 000 77 11)", not girdi)
    r, girdi = web(uye2.telefon, SIFRE, ip)
    kontrol("aynı IP'den başka numara etkilenmez", girdi)
    r, girdi = web(uye.telefon, SIFRE, yeni_ip())
    kontrol("saldırgan müşteriyi kilitleyemez: müşteri kendi bağlantısından girer", girdi)

    print("— pencere bitince yeniden denenebilir (kalıcı kilit yok)")
    ip = yeni_ip()
    for i in range(6): web(uye.telefon, "yanlis", ip)
    istek = type("R", (), {"META": {"REMOTE_ADDR": VEKIL, "HTTP_X_FORWARDED_FOR": ip}})()
    for anahtar in giris_siniri._anahtarlar(istek, uye.telefon):
        kayit = caches["giris"].get(anahtar)
        if kayit: caches["giris"].set(anahtar, (kayit[0], time.time() - 1))
    r, girdi = web(uye.telefon, SIFRE, ip)
    kontrol("süre dolunca aynı IP'den doğru şifreyle girilir", girdi, r.status_code)

    print("— numaraya çok adresten deneme: genel sınır (50)")
    caches["giris"].clear()
    for i in range(giris_siniri.GENEL_NUMARA_SINIRI):
        web(uye.telefon, "yanlis", yeni_ip())
    r, girdi = web(uye.telefon, SIFRE, yeni_ip())
    kontrol("50 farklı adresten denemeden sonra yeni adresten de durur",
            not girdi and giris_siniri.SINIR_METNI in r.content.decode())
    caches["giris"].clear()

    print("— tek adres, engellendikten sonra da denemeye devam etse müşteriyi kilitleyemez")
    # Ön denetimi olmayan yol (yönetim paneli formu doğrudan authenticate çağırır).
    from django.contrib.auth import authenticate
    ip = yeni_ip()
    istek = type("R", (), {"META": {"REMOTE_ADDR": VEKIL, "HTTP_X_FORWARDED_FOR": ip}})()
    for i in range(60):          # 5'ten sonrası engelleniyor; genel sayaca yazılmamalı
        authenticate(istek, username=uye.telefon, password="yanlis")
    r, girdi = web(uye.telefon, SIFRE, yeni_ip())
    kontrol("tek adresten 60 deneme sonrası müşteri başka adresten girer", girdi)
    caches["giris"].clear()

    print("— deneme şifreden önce sayılır")
    ip = yeni_ip()
    for i in range(5): giris_siniri.deneme_say(type("R", (), {"META": {"REMOTE_ADDR": VEKIL, "HTTP_X_FORWARDED_FOR": ip}})(), uye.telefon)
    r, girdi = web(uye.telefon, SIFRE, ip)
    kontrol("sayaç 5'teyken (sonuçlanmamış istekler) 6. deneme reddedilir", not girdi)
    caches["giris"].clear()

    print("— başarılı giriş sayacı sıfırlar")
    ip = yeni_ip()
    for i in range(4): web(uye.telefon, "yanlis", ip)
    web(uye.telefon, SIFRE, ip)
    for i in range(4): web(uye.telefon, "yanlis", ip)
    r, girdi = web(uye.telefon, SIFRE, ip)
    kontrol("4 yanlış + doğru + 4 yanlış sonrası girilebilir", girdi)

    print("— kayıtlı olmayan numara: aynı mesajlar (numara sızmaz)")
    ip = yeni_ip()
    r_kayitli, _ = web(uye2.telefon, "yanlis", ip)
    r_yok, _ = web("5559998877", "yanlis", ip)
    hata_kayitli = [m for m in r_kayitli.context["form"].non_field_errors()]
    hata_yok = [m for m in r_yok.context["form"].non_field_errors()]
    kontrol("yanlış şifre ile olmayan numara aynı mesajı alır", hata_kayitli == hata_yok, (hata_kayitli, hata_yok))
    for i in range(5): r_yok, _ = web("5559998877", "yanlis", ip)
    kontrol("olmayan numara da beklemeye düşer (sınır mesajı aynı)",
            giris_siniri.SINIR_METNI in r_yok.content.decode())

    print("— mobil API")
    caches["giris"].clear()
    ip = yeni_ip()
    for i in range(5): r = api(uye.telefon, "yanlis", ip)
    kontrol("5. yanlış deneme 400", r.status_code == 400, r.status_code)
    r = api(uye.telefon, SIFRE, ip)
    kontrol("6. deneme 429, token yok", r.status_code == 429 and "token" not in r.json(), r.status_code)
    kontrol("API mesajı Türkçe ve genel", r.json().get("hata") == giris_siniri.SINIR_METNI, r.content[:120])

    if admin is not None:
        print("— /yonetim/ girişi de aynı sınırda")
        ip = yeni_ip()
        c = Client(REMOTE_ADDR=VEKIL, HTTP_X_FORWARDED_FOR=ip)
        for i in range(5):
            c.post("/yonetim/login/", {"username": admin.telefon, "password": "yanlis"}, HTTP_HOST="localhost")
        c.post("/yonetim/login/", {"username": admin.telefon, "password": SIFRE}, HTTP_HOST="localhost")
        kontrol("yönetim paneline 6. denemede doğru şifreyle de girilemez", "_auth_user_id" not in c.session)
        caches["giris"].clear()
        c = Client(REMOTE_ADDR=VEKIL, HTTP_X_FORWARDED_FOR=yeni_ip())
        c.post("/yonetim/login/", {"username": admin.telefon, "password": SIFRE}, HTTP_HOST="localhost")
        kontrol("sınır yokken yönetim paneline doğru şifreyle girilir (karşı deneme)", "_auth_user_id" in c.session)

    print("— IP başına dakikada 20 deneme")
    caches["giris"].clear()
    ip = yeni_ip()
    for i in range(20):
        web(f"55500{i:05d}", "yanlis", ip)          # her seferinde başka numara
    r, girdi = web(uye2.telefon, SIFRE, ip)
    kontrol("21. deneme aynı IP'den doğru şifreyle de durur", not girdi and giris_siniri.SINIR_METNI in r.content.decode())
    r, girdi = web(uye2.telefon, SIFRE, yeni_ip())
    kontrol("başka IP'den aynı numara girer", girdi)

    print("— Docker ağ geçidi arkasında iki müşteri ayrı sayılır")
    caches["giris"].clear()
    ip_a, ip_b = yeni_ip(), yeni_ip()
    for i in range(5): web(uye.telefon, "yanlis", ip_a)
    r, girdi = web(uye.telefon, SIFRE, ip_a)
    kontrol("A adresi 6. denemede durur", not girdi)
    r, girdi = web(uye.telefon, SIFRE, ip_b)
    kontrol("B adresi aynı numarayla ilk denemede girer (aynı ağ geçidinden gelse de)", girdi)
    for ip_x in ("172.18.0.1", "10.0.0.5", "192.168.1.10", "::1", "127.0.0.1"):
        kontrol(f"{ip_x} vekil sayılır, XFF okunur",
                giris_siniri.istemci_ip(type("R", (), {"META": {"REMOTE_ADDR": ip_x, "HTTP_X_FORWARDED_FOR": "198.51.100.7"}})()) == "198.51.100.7")
    caches["giris"].clear()

    print("— uydurma X-Forwarded-For'a güvenilmez")
    kontrol("yerel vekilden gelen başlık okunur",
            giris_siniri.istemci_ip(type("R", (), {"META": {"REMOTE_ADDR": "127.0.0.1", "HTTP_X_FORWARDED_FOR": "198.51.100.7"}})()) == "198.51.100.7")
    kontrol("dışarıdan doğrudan gelen başlık yok sayılır",
            giris_siniri.istemci_ip(type("R", (), {"META": {"REMOTE_ADDR": "45.67.88.9", "HTTP_X_FORWARDED_FOR": "1.2.3.4"}})()) == "45.67.88.9")
    kontrol("birden çok değerde en sağdaki (vekilin yazdığı) alınır",
            giris_siniri.istemci_ip(type("R", (), {"META": {"REMOTE_ADDR": "127.0.0.1", "HTTP_X_FORWARDED_FOR": "1.2.3.4, 198.51.100.8"}})()) == "198.51.100.8")

    caches["giris"].clear()
    c = Client(REMOTE_ADDR=VEKIL)
    for i in range(25):
        c.post("/giris/", {"telefon": f"55501{i:05d}", "sifre": "yanlis"}, HTTP_HOST="localhost")
    r, girdi = web(uye2.telefon, SIFRE, "127.0.0.1")
    c = Client(REMOTE_ADDR=VEKIL)
    c.post("/giris/", {"telefon": uye2.telefon, "sifre": SIFRE}, HTTP_HOST="localhost")
    kontrol("başlıksız yerel istek (sunucu içi) IP sınırına girmez", "_auth_user_id" in c.session)
    ip = yeni_ip()
    for i in range(20): web(f"55502{i:05d}", "yanlis", ip)

    print("— başlık değeri özel adres ya da bozuksa muafiyet yok")
    R = lambda uzak, xff=None: type("R", (), {"META": {"REMOTE_ADDR": uzak, **({"HTTP_X_FORWARDED_FOR": xff} if xff is not None else {})}})()
    kontrol("vekilden başlıksız: muaf", giris_siniri._istemci(R(VEKIL)) == (VEKIL, False))
    kontrol("vekilden özel adresli başlık: sınıra tabi", giris_siniri._istemci(R(VEKIL, "192.168.1.5")) == ("192.168.1.5", True))
    kontrol("vekilden bozuk başlık: vekil adresiyle sınıra tabi", giris_siniri._istemci(R(VEKIL, "x' OR 1=1")) == (VEKIL, True))
    kontrol("genel adresten doğrudan: başlık yok sayılır, tabi", giris_siniri._istemci(R("45.67.88.9", "1.2.3.4")) == ("45.67.88.9", True))
    caches["giris"].clear()
    c = Client(REMOTE_ADDR=VEKIL, HTTP_X_FORWARDED_FOR="192.168.1.5")
    for i in range(20): c.post("/giris/", {"telefon": f"55503{i:05d}", "sifre": "yanlis"}, HTTP_HOST="localhost")
    c.post("/giris/", {"telefon": uye2.telefon, "sifre": SIFRE}, HTTP_HOST="localhost")
    kontrol("özel adresli başlıkla 21. deneme durur", "_auth_user_id" not in c.session)
    with override_settings(GIRIS_VEKIL_AGLARI=["172.18.0.0/16"]):
        kontrol("ayarla daraltılınca 10.0.0.5 vekil sayılmaz",
                giris_siniri.istemci_ip(R("10.0.0.5", "45.67.88.1")) == "10.0.0.5")
        kontrol("daraltılmış ayarda 172.18.0.1 vekil", giris_siniri.istemci_ip(R(VEKIL, "45.67.88.1")) == "45.67.88.1")
    caches["giris"].clear()
    ip = yeni_ip()
    for i in range(20): web(f"55502{i:05d}", "yanlis", ip)

    print("— KVKK: önbellek tablosunda numara ve IP açık yazılmaz")
    with connection.cursor() as imlec:
        imlec.execute("SELECT cache_key FROM bostanhane_giris_sayaci")
        anahtarlar = " ".join(satir[0] for satir in imlec.fetchall())
    kontrol("tabloda sayaç var", "giris:" in anahtarlar)
    kontrol("anahtarlarda telefon ve IP yok", uye2.telefon not in anahtarlar and "45.67.89" not in anahtarlar)

    print("— uygulama kayıt ucu: IP ve numara sınırı")
    from rest_framework.test import APIClient
    from core.models import IlgiKaydi, Mahalle
    def api(ip):
        return APIClient(REMOTE_ADDR=VEKIL, HTTP_X_FORWARDED_FOR=ip)
    def kayit(c, tel, onay=True):
        return c.post("/api/v1/kayit/", {"telefon": tel, "ad_soyad": "Sınır Denemesi", "sifre": SIFRE,
                                         "kvkk_onayi": onay, "kosullar_onayi": onay},
                      format="json", HTTP_HOST="localhost").status_code
    caches["giris"].clear()
    hedef = uye.telefon                       # kayıtlı numara: tarama senaryosu
    kodlar = [kayit(api(yeni_ip()), hedef) for i in range(6)]
    kontrol("numaraya 5 deneme 400 (kayıtlı), 6.sı farklı adresten de 429",
            kodlar[:5] == [400] * 5 and kodlar[5] == 429, kodlar)
    r = api(yeni_ip()).post("/api/v1/kayit/", {"telefon": hedef}, format="json", HTTP_HOST="localhost")
    kontrol("429 mesajı genel (numaradan söz etmez)",
            r.status_code == 429 and r.json()["hata"] == giris_siniri.GENEL_SINIR_METNI, r.content[:120])
    caches["giris"].clear()
    c = api(yeni_ip())
    kodlar = [kayit(c, f"55509{i:05d}", onay=False) for i in range(11)]
    kontrol("aynı IP dakikada 10 deneme, 11.si 429", kodlar[:10] == [400] * 10 and kodlar[10] == 429, kodlar)
    caches["giris"].clear()
    ip_k = yeni_ip(); c = api(ip_k)
    yeniler = [f"55508{i:05d}" for i in range(11)]
    Kullanici.objects.filter(telefon__in=yeniler).delete()
    kodlar = []
    for i, tel in enumerate(yeniler):
        if i and i % 9 == 0:                  # dakikalık deneme sınırına takılmasın
            caches["giris"].delete(giris_siniri._anahtar("kayit_ip", ip_k))
        kodlar.append(kayit(c, tel))
    kontrol("aynı IP saatte 10 başarılı kayıt, 11.si 429", kodlar[:10] == [201] * 10 and kodlar[10] == 429, kodlar)
    kontrol("11. kayıt açılmadı", Kullanici.objects.filter(telefon__in=yeniler).count() == 10)
    Kullanici.objects.filter(telefon__in=yeniler).delete()
    kontrol("başka adresten kayıt sürer (CGNAT dışı müşteri)", kayit(api(yeni_ip()), yeniler[0]) == 201)
    Kullanici.objects.filter(telefon__in=yeniler).delete()
    caches["giris"].clear()
    ip_y = yeni_ip(); R = type("R", (), {"META": {"REMOTE_ADDR": VEKIL, "HTTP_X_FORWARDED_FOR": ip_y}})()
    for i in range(10):
        giris_siniri.kayit_denemesi(R, f"55506{i:05d}")       # sonuçlanmamış 10 istek
    kontrol("sonuçlanmamış 10 kayıt varken 11.si 429 (aynı anda gelenler sınırı aşamaz)",
            kayit(api(ip_y), "5550600099") == 429)
    caches["giris"].clear()
    ip_y = yeni_ip(); c = api(ip_y)
    for i in range(9): kayit(c, f"55506{i:05d}", onay=False)
    caches["giris"].delete(giris_siniri._anahtar("kayit_ip", ip_y))
    Kullanici.objects.filter(telefon="5550600098").delete()
    kontrol("geçmeyen formlar başarılı kayıt hakkını yemez", kayit(c, "5550600098") == 201)
    Kullanici.objects.filter(telefon="5550600098").delete()
    kontrol("sunucu içi başlıksız istek IP sınırına girmez",
            giris_siniri.kayit_denemesi(type("R", (), {"META": {"REMOTE_ADDR": VEKIL}})(), "") is False)

    print("— uygulama mahalle talebi: IP başına saatte 10")
    caches["giris"].clear()
    disari = Mahalle.objects.exclude(hizmet_kayitlari__aktif=True).select_related("ilce").order_by("pk").first()
    c = api(yeni_ip())
    teller = [f"55507{i:05d}" for i in range(11)]
    IlgiKaydi.objects.filter(telefon__in=teller).delete()
    kodlar = [c.post("/api/v1/mahalle-talebi/", {"il": disari.ilce.il_id, "ilce": disari.ilce_id,
                                                 "mahalle": disari.pk, "ad_soyad": "Talep Sınırı",
                                                 "telefon": t, "kvkk_onayi": True},
                     format="json", HTTP_HOST="localhost").status_code for t in teller]
    ip_t = yeni_ip(); R = type("R", (), {"META": {"REMOTE_ADDR": VEKIL, "HTTP_X_FORWARDED_FOR": ip_t}})()
    for i in range(10): giris_siniri.talep_denemesi(R)
    kontrol("sonuçlanmamış 10 talep varken 11.si reddedilir", giris_siniri.talep_denemesi(R) is True)
    kontrol("geçmeyen talep sayılmaz", (lambda: (giris_siniri.talep_geri_al(R),
            giris_siniri.talep_denemesi(R))[1])() is False)
    kontrol("10 talep kabul, 11.si 429", all(k in (200, 201) for k in kodlar[:10]) and kodlar[10] == 429, kodlar)
    IlgiKaydi.objects.filter(telefon__in=teller).delete()
    caches["giris"].clear()

    print("— girişli üyeye şifre yeniden sorulan yerler: hesap başına 15 dakikada 5 deneme")
    from rest_framework.authtoken.models import Token
    YENI = "Yeni-Sifre-2026!x"
    def tokenli(k):
        t, _ = Token.objects.get_or_create(user=k)
        return Client(REMOTE_ADDR=VEKIL, HTTP_X_FORWARDED_FOR=yeni_ip(),
                      HTTP_AUTHORIZATION=f"Token {t.key}"), t.key
    def api_sifre(c, eski, yeni=YENI):
        return c.post("/api/v1/sifre/", {"eski_sifre": eski, "yeni_sifre": yeni},
                      content_type="application/json", HTTP_HOST="localhost")

    caches["giris"].clear()
    s1 = deneme_uyesi("5550007741")
    c, eski_token = tokenli(s1)
    kodlar = [api_sifre(c, "yanlis-eski").status_code for _ in range(5)]
    r = api_sifre(c, SIFRE)
    s1.refresh_from_db()
    kontrol("API şifre: 5 yanlış eski şifre 400, 6.sı doğru olsa da 429",
            kodlar == [400] * 5 and r.status_code == 429, (kodlar, r.status_code))
    kontrol("API şifre: engellenen istekte şifre değişmedi", s1.check_password(SIFRE))
    kontrol("başka IP'den de engel sürer (sayaç hesap başına)",
            api_sifre(tokenli(s1)[0], SIFRE).status_code == 429)

    caches["giris"].clear()
    s2 = deneme_uyesi("5550007742")
    c, eski_token = tokenli(s2)
    for _ in range(4): api_sifre(c, "yanlis-eski")
    r = api_sifre(c, SIFRE, "1")
    kontrol("doğru eski şifre + geçersiz yeni şifre: 400, alan yeni_sifre", r.status_code == 400
            and "yeni_sifre" in r.json().get("alanlar", r.json()), r.content[:200])
    kodlar = [api_sifre(c, "yanlis-eski").status_code for _ in range(5)]
    kontrol("doğru eski şifre sayacı sıfırlar (sonraki 5 yanlış yine 400)", kodlar == [400] * 5, kodlar)

    caches["giris"].clear()
    s3 = deneme_uyesi("5550007743")
    c, eski_token = tokenli(s3)
    r = api_sifre(c, SIFRE)
    yeni_token = r.json().get("token") if r.status_code == 200 else None
    s3.refresh_from_db()
    kontrol("API şifre değişti, cevapta yeni token var", r.status_code == 200 and yeni_token
            and yeni_token != eski_token and s3.check_password(YENI), r.content[:200])
    eski_c = Client(HTTP_AUTHORIZATION=f"Token {eski_token}")
    yeni_c = Client(HTTP_AUTHORIZATION=f"Token {yeni_token}")
    kontrol("eski token artık geçmez (401)",
            eski_c.get("/api/v1/ben/", HTTP_HOST="localhost").status_code == 401)
    kontrol("yeni token çalışır",
            yeni_c.get("/api/v1/ben/", HTTP_HOST="localhost").status_code == 200)
    kontrol("üyenin tek token'ı kaldı", Token.objects.filter(user=s3).count() == 1)

    caches["giris"].clear()
    s4 = deneme_uyesi("5550007744")
    c, _t = tokenli(s4)
    sil = lambda sifre: c.post("/api/v1/hesap-sil/", {"sifre": sifre},
                               content_type="application/json", HTTP_HOST="localhost")
    kodlar = [sil("yanlis").status_code for _ in range(5)]
    r = sil(SIFRE)
    s4.refresh_from_db()
    kontrol("API hesap sil: 5 yanlış 400, 6.sı doğru olsa da 429, hesap açık",
            kodlar == [400] * 5 and r.status_code == 429 and s4.is_active, (kodlar, r.status_code))

    caches["giris"].clear()
    s5 = deneme_uyesi("5550007745")
    w = Client(REMOTE_ADDR=VEKIL, HTTP_X_FORWARDED_FOR=yeni_ip()); w.force_login(s5)
    wsifre = lambda eski: w.post("/hesabim/", {"sifre": "1", "old_password": eski,
                                                "new_password1": YENI, "new_password2": YENI},
                                 HTTP_HOST="localhost", follow=True)
    for _ in range(5): wsifre("yanlis-eski")
    r = wsifre(SIFRE)
    s5.refresh_from_db()
    kontrol("web şifre: 6. denemede sınır mesajı, şifre değişmedi",
            giris_siniri.SIFRE_SINIR_METNI in r.content.decode() and s5.check_password(SIFRE))

    caches["giris"].clear()
    s6 = deneme_uyesi("5550007746")
    w = Client(REMOTE_ADDR=VEKIL, HTTP_X_FORWARDED_FOR=yeni_ip()); w.force_login(s6)
    for _ in range(5):
        w.post("/hesap-silme/", {"onay": "1", "sifre": "yanlis"}, HTTP_HOST="localhost")
    r = w.post("/hesap-silme/", {"onay": "1", "sifre": SIFRE}, HTTP_HOST="localhost")
    s6.refresh_from_db()
    kontrol("web hesap silme: 6. denemede sınır mesajı, hesap açık",
            giris_siniri.SIFRE_SINIR_METNI in r.content.decode() and s6.is_active)
    caches["giris"].clear()

    print("— önbellek tablosu yoksa giriş kapanmaz")
    caches["giris"].clear()
    with override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
                                   "giris": {"BACKEND": "django.core.cache.backends.db.DatabaseCache",
                                             "LOCATION": "olmayan_tablo"}}):
        r, girdi = web(uye2.telefon, SIFRE, yeni_ip())
        kontrol("tablo yokken doğru şifreyle girilir", girdi, r.status_code)
        r, girdi = web(uye2.telefon, "yanlis", yeni_ip())
        kontrol("tablo yokken yanlış şifre yine reddedilir", not girdi)

caches["giris"].clear()
print(f"\nSONUÇ: {'hepsi geçti' if hata == 0 else f'{hata} hata'}")
raise SystemExit(1 if hata else 0)
