"""
Bostanhane — Django ayarları

Bu dosya, `django-admin startproject bostanhane .` komutunun oluşturduğu
bostanhane/settings.py dosyasının yerine geçer.

Buradaki mantık: şifreler ve anahtarlar kodun içinde durmaz, .env dosyasından okunur.
Böylece kodu git'e gönderdiğinizde şifreleriniz dışarı sızmaz.
"""

from pathlib import Path
import os
from dotenv import load_dotenv

# Proje kök klasörü (manage.py'nin bulunduğu yer)
BASE_DIR = Path(__file__).resolve().parent.parent

# .env dosyasını oku
load_dotenv(BASE_DIR / ".env")


def ayar(anahtar, varsayilan=None):
    """Ortam değişkenini okur, yoksa varsayılanı döner."""
    return os.environ.get(anahtar, varsayilan)


# --------------------------------------------------------------------------
# Temel
# --------------------------------------------------------------------------
SECRET_KEY = ayar("DJANGO_SECRET_KEY", "gelistirme-icin-gecici-anahtar")
DEBUG = ayar("DJANGO_DEBUG", "True") == "True"
ALLOWED_HOSTS = [h.strip() for h in ayar("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]

# Railway her dağıtımda geçici bir adres verir; onu da listeye ekle
RAILWAY_ADRES = ayar("RAILWAY_PUBLIC_DOMAIN")
if RAILWAY_ADRES:
    ALLOWED_HOSTS.append(RAILWAY_ADRES)

# Form gönderiminde tarayıcı bu listeyi kontrol eder
CSRF_TRUSTED_ORIGINS = [f"https://{a}" for a in ALLOWED_HOSTS if a not in ("127.0.0.1", "localhost")]

# Canlıda (DEBUG kapalıyken) güvenlik ayarları
if not DEBUG:
    SECURE_SSL_REDIRECT = True                 # http ile gelen https'e yönlenir
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # Bir yıl (SUNUCU 11.12). Alt alan adları Ersin onayıyla açıldı (SUNUCU 15.12);
    # "preload" bilerek yok: geri alınması çok zor.
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    X_FRAME_OPTIONS = "DENY"

# --------------------------------------------------------------------------
# Uygulamalar
# --------------------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

UCUNCU_PARTI_APPS = [
    "rest_framework",
    "rest_framework.authtoken",   # mobil uygulamanın girişi (api uygulaması)
    "storages",          # nesne depolama (R2 / B2 / S3) — aşağıdaki Medya bölümü
]

# Bostanhane uygulamaları — yeni modül ekledikçe buraya eklenecek
BOSTANHANE_APPS = [
    "core",
    "hesaplar",
    "katalog",
    "siparis",
    "odeme",
    "depo",
    "lojistik",
    "talep",
    "bildirim",
    "api",
    "panel",     # telefon paneli /panel/ (PWA, talimat 06.12) — modeli yok
]

INSTALLED_APPS = DJANGO_APPS + UCUNCU_PARTI_APPS + BOSTANHANE_APPS

# Mobil API (`/api/v1/`). Token girişi: tek sunucu, iptali basit (token silinir).
# Varsayılan girişli — vitrin de: teslim günü üyenin adresine bağlı, anonim vitrinin
# anlamı yok. Tarayıcıda gezilebilir API (BrowsableAPIRenderer) bilerek yok: canlıda
# açık bir uç demek; geliştirirken curl ya da dene_api.py yetiyor.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "UNAUTHENTICATED_USER": None,
}

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "core.guvenlik.IzinPolitikasiMiddleware",
]

ROOT_URLCONF = "bostanhane.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.baglam.site_baglami",
            ],
            # para / miktar / telefon filtreleri her şablonda yüklemesiz kullanılsın:
            # biri {% load bostan %} yazmayı unutunca sayfa hata vermesin.
            "builtins": ["core.templatetags.bostan"],
        },
    },
]

WSGI_APPLICATION = "bostanhane.wsgi.application"

# --------------------------------------------------------------------------
# Veritabanı
#
# .env dosyasındaki DB_MOTOR değeri neyse o kullanılır:
#   sqlite   → tek dosyalık veritabanı, kurulum gerektirmez (başlangıç için)
#   postgres → PostgreSQL (canlı ortamda bunu kullanacağız)
#
# Şu an sqlite ile başlıyoruz. PostgreSQL kurulunca .env'de tek satır
# değiştirip geçeceğiz; kodun geri kalanı aynı kalır.
# --------------------------------------------------------------------------
DB_MOTOR = ayar("DB_MOTOR", "sqlite").lower()
DATABASE_URL = ayar("DATABASE_URL")

if DATABASE_URL:
    # Railway gibi servisler bağlantıyı tek bir adres olarak verir.
    import dj_database_url
    DATABASES = {"default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)}
elif DB_MOTOR == "postgres":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": ayar("DB_NAME", "bostanhane"),
            "USER": ayar("DB_USER", "postgres"),
            "PASSWORD": ayar("DB_PASSWORD", ""),
            "HOST": ayar("DB_HOST", "127.0.0.1"),
            "PORT": ayar("DB_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "bostanhane.sqlite3",
        }
    }

# Canlıda sessizce SQLite'a düşmek, olabilecek en sinsi hatalardan biri:
# `DATABASE_URL` unutulursa site ya da zamanlanmış komut **hata vermeden**
# boş bir veritabanıyla çalışır. Kesim komutu "kesilecek gün yok" deyip
# başarıyla biter; haftalarca çalışıyor sanırsın, hiçbir şey kesilmez.
# (Claude Code 3 Ekim'de kesim servisini kurarken bu tuzağı fark etti.)
#
# Bu yüzden canlıda SQLite'a düşmek hata sayılıyor: erken ve gürültülü çöksün.
if not DEBUG and DATABASES["default"]["ENGINE"].endswith("sqlite3"):
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured(
        "Canlı ortamda (DJANGO_DEBUG=False) veritabanı SQLite'a düştü. "
        "DATABASE_URL tanımlı değil ya da DB_MOTOR=postgres değil. "
        "Railway'de her servise DATABASE_URL=${{Postgres.DATABASE_URL}} verilmeli — "
        "web servisine de, zamanlanmış kesim servisine de."
    )

# --------------------------------------------------------------------------
# Kullanıcı modeli
#
# Django'nun hazır kullanıcı tablosu yerine kendi modelimizi kullanıyoruz:
# giriş anahtarı kullanıcı adı değil **telefon numarası**.
#
# Bu satır projenin en başında konur. Sonradan değiştirmek veritabanının
# sıfırlanmasını gerektirir, çünkü bütün yetki tabloları buna bağlanır.
# --------------------------------------------------------------------------
AUTH_USER_MODEL = "hesaplar.Kullanici"

# Giriş deneme sınırı (12.12, SUNUCU onayı): web, mobil ve /yonetim/ girişinin
# hepsi bu arka uçtan geçer. Ayrıntı hesaplar/giris_siniri.py.
AUTHENTICATION_BACKENDS = ["hesaplar.giris_siniri.SinirliGirisArkaUcu"]

# "default" Django'nun varsayılanı (süreç içi) kalır. Giriş sayaçları gunicorn
# işçileri arasında paylaşılmalı; o yüzden veritabanı tablosunda. Tablo
# `createcachetable` ile kurulur (Procfile ve CI'da); yoksa giriş yine çalışır.
CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
    "giris": {"BACKEND": "django.core.cache.backends.db.DatabaseCache",
              "LOCATION": "bostanhane_giris_sayaci"},
}

# Site üyeleri /giris/ ekranından girer; yönetim paneli kendi girişini kullanır.
LOGIN_URL = "giris"
# Oturum 30 gün: telefon paneli (/panel/) ana ekrandan açılıyor, yönetici her
# açılışta şifre girmesin (talimat 06.12 §1). Django'nun varsayılanı 14 gün.
SESSION_COOKIE_AGE = 60 * 60 * 24 * 30
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

# --------------------------------------------------------------------------
# Ödeme
# --------------------------------------------------------------------------
# Sanal POS seçilene kadar "deneme": gerçek para hareketi yok. Vitrin "acik"
# moddayken deneme sağlayıcı kullanılamaz (odeme.saglayicilar.saglayici_sec).
ODEME_SAGLAYICI = ayar("ODEME_SAGLAYICI", "deneme")
# Doluysa deneme sağlayıcı her isteği bu hatayla reddeder ("51|Yetersiz bakiye").
# Ödeme reddedilince akışı denemek için; canlıda boş kalır.
DENEME_ODEME_HATASI = ayar("DENEME_ODEME_HATASI", "")

# --------------------------------------------------------------------------
# Bildirim (SMS ve e-posta)
# --------------------------------------------------------------------------
# SMS firması sözleşmesi imzalanana kadar "deneme": hiçbir yere mesaj gitmez,
# defterde "gönderildi" yazar. Vitrin "acik" moddayken deneme göndericisi
# kullanılamaz (bildirim.saglayicilar.sms_saglayici_sec bunu reddeder) —
# müşteriye mesaj gitmediği hâlde gitmiş görünmesi sessiz bir hatadır.
SMS_SAGLAYICI = ayar("SMS_SAGLAYICI", "deneme")

# Doluysa bütün bildirim gönderimleri bu hatayla reddedilir. Hata yolunu
# denemek için (mesaj gitmeyince sipariş bozuluyor mu): "Operatör reddetti".
DENEME_BILDIRIM_HATASI = ayar("DENEME_BILDIRIM_HATASI", "")

# Gönderen adı (başlık). SMS sözleşmesi **asarge** adına yapılıyor ve aynı
# hesabın altında iki başlık duracak: BOSTANHANE ve SECMENNEDIYOR. Hesapta
# birden fazla başlık olduğu için her istekte hangisiyle gönderileceği açıkça
# yazılmalı — yazılmazsa firma kendi varsayılanını kullanır ve Bostanhane
# müşterisine öteki markanın adıyla mesaj gidebilir.
#
# Başlık tahsis edilene kadar boş kalıyor; vitrin gerçek satışa açılırken boş
# olursa sistem başlamayı reddediyor (bildirim.saglayicilar.sms_saglayici_sec).
SMS_BASLIK = ayar("SMS_BASLIK", "")

# SMS metninin sonuna eklenen imza. **Başlık tanımlıysa kendiliğinden boşalıyor:**
# telefonda mesaj zaten BOSTANHANE başlığıyla görünüyor, imza aynı bilgiyi
# tekrar edip her mesajda 12 karakter yiyor. Türkçe karakterli SMS'te sınır 70
# karakter olduğu için bu, mesajın tek parça mı iki parça mı faturalandığını
# belirliyor — yani doğrudan fatura demek. Elle boşaltmayı beklemiyoruz; başlık
# geldiği gün imza kendiliğinden kalkıyor.
#
# Başlık yoksa imza duruyor: müşteri mesajın kimden geldiğini başka türlü
# anlayamaz.
SMS_IMZA = ayar("SMS_IMZA", "" if SMS_BASLIK else "Bostanhane")

# Tarayıcı bildirimi (Web Push, VAPID) — ORTAK-ALTYAPI 09.12, İş 1.
# Üçü de doluysa açık; biri boşsa özellik KAPALI ve kod sessizce hiçbir şey yapmaz.
# Anahtar çiftini SUNUCU üretip sunucudaki .env'e koyar; depoya girmez.
VAPID_PUBLIC_KEY = ayar("VAPID_PUBLIC_KEY", "").strip()
VAPID_PRIVATE_KEY = ayar("VAPID_PRIVATE_KEY", "").strip()
VAPID_SUBJECT = ayar("VAPID_SUBJECT", "").strip()      # "mailto:..." ya da "https://..."
WEB_PUSH_ACIK = bool(VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY and VAPID_SUBJECT)

# Hata takibi (GlitchTip, Sentry uyumlu) — ORTAK-ALTYAPI 09.12, İş 6.
# SENTRY_DSN boşsa kapalı. Kişisel veri temizliği core/hata_takibi.py'de.
SENTRY_DSN = ayar("SENTRY_DSN", "").strip()
from core.hata_takibi import kur as _hata_takibini_kur  # noqa: E402
HATA_TAKIBI_ACIK = _hata_takibini_kur(SENTRY_DSN, ortam=ayar("SENTRY_ORTAM", "canli"),
                                      surum=ayar("SENTRY_SURUM", ""))

# Ziyaretçi sayımı (Umami, kendi sunucumuz) — ORTAK-ALTYAPI 09.12, İş 5.
# İkisi de doluysa betik herkese açık sayfalara eklenir; biri boşsa eklenmez.
UMAMI_URL = ayar("UMAMI_URL", "").strip()          # ör. https://istatistik.asarge.com
UMAMI_SITE_ID = ayar("UMAMI_SITE_ID", "").strip()

# Robot koruması (Cloudflare Turnstile) — ORTAK-ALTYAPI 09.12, İş 4. İkisi de doluysa açık.
TURNSTILE_SITE_KEY = ayar("TURNSTILE_SITE_KEY", "").strip()
TURNSTILE_SECRET_KEY = ayar("TURNSTILE_SECRET_KEY", "").strip()

# İçerik güvenlik politikası (CSP) — SUNUCU 11.12: önce YALNIZ RAPOR.
# Tarayıcı hiçbir şeyi engellemez; kurala uymayan yükleme /csp-rapor/ ucuna
# bildirilir ve günlüğe düşer. Birkaç gün temiz kalırsa zorunlu (SECURE_CSP) yapılır.
# 'unsafe-inline' şimdilik şart: birkaç şablonda satır içi <script> ve style="" var.
from django.utils.csp import CSP  # noqa: E402

def _koken(adres):
    adres = (adres or "").strip().rstrip("/")
    if not adres.startswith(("https://", "http://")):
        adres = "https://" + adres if adres else ""
    return "/".join(adres.split("/")[:3]) if adres else ""

_umami = _koken(UMAMI_URL)
_medya = _koken(ayar("S3_PUBLIC_URL", ""))
SECURE_CSP_REPORT_ONLY = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF, CSP.UNSAFE_INLINE, "https://challenges.cloudflare.com"] + ([_umami] if _umami else []),
    "style-src": [CSP.SELF, CSP.UNSAFE_INLINE, "https://fonts.googleapis.com"],
    "font-src": [CSP.SELF, "https://fonts.gstatic.com"],
    "img-src": [CSP.SELF, "data:", "blob:"] + ([_medya] if _medya else []),
    "connect-src": [CSP.SELF] + ([_umami] if _umami else []),
    "frame-src": ["https://challenges.cloudflare.com"],
    "worker-src": [CSP.SELF],
    "manifest-src": [CSP.SELF],
    "object-src": [CSP.NONE],
    "base-uri": [CSP.SELF],
    "form-action": [CSP.SELF],
    "frame-ancestors": [CSP.NONE],
    "report-uri": "/csp-rapor/",
}

# E-posta: ayar verilmezse Django konsola yazar — geliştirmede istediğimiz bu.
# Canlıda SMTP bilgileri .env'den gelir.
EMAIL_HOST = ayar("EMAIL_HOST", "")
if EMAIL_HOST:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_PORT = int(ayar("EMAIL_PORT", "587"))
    EMAIL_USE_TLS = ayar("EMAIL_USE_TLS", "True").lower() in ("1", "true", "evet")
    EMAIL_HOST_USER = ayar("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = ayar("EMAIL_HOST_PASSWORD", "")
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = ayar("DEFAULT_FROM_EMAIL", "Bostanhane <bilgi@bostanhane.com>")

# --------------------------------------------------------------------------
# Parola kuralları
# --------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --------------------------------------------------------------------------
# Dil ve saat
# --------------------------------------------------------------------------
LANGUAGE_CODE = "tr"
TIME_ZONE = "Europe/Istanbul"
USE_I18N = True
USE_TZ = True

# --------------------------------------------------------------------------
# Statik dosyalar ve medya (ürün görselleri)
# --------------------------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# --------------------------------------------------------------------------
# Medya (ürün ve kategori görselleri) — nesne depolama
#
# Yüklenen dosyalar sunucu diskine YAZILMAZ. Sebebi iki tane:
#   1. Railway'in dosya sistemi kalıcı değil; sonraki dağıtımda dosya silinir.
#   2. Kalıcı disk kiralasak bile Hobby planında 5 GB sınırı var ve bu sert sınır.
#
# Bu yüzden görseller S3 uyumlu bir nesne depolamaya gider. R2, Backblaze B2 ve
# AWS S3 aynı protokolü konuşur; hangisini kullandığınız yalnızca `S3_ENDPOINT_URL`
# ve `S3_REGION` değerlerini değiştirir, kod aynı kalır.
#
# Anahtarlar tanımlı değilse yerel diske düşer — bilgisayarda çalışırken hiçbir
# kurulum gerekmesin diye. Canlıda tanımsızsa `manage.py check` uyarı verir.
# --------------------------------------------------------------------------
S3_ACCESS_KEY_ID = ayar("S3_ACCESS_KEY_ID")
S3_SECRET_ACCESS_KEY = ayar("S3_SECRET_ACCESS_KEY")
S3_BUCKET = ayar("S3_BUCKET")
S3_ENDPOINT_URL = ayar("S3_ENDPOINT_URL")      # R2/B2 için şart, AWS S3'te boş
S3_REGION = ayar("S3_REGION", "auto")          # R2: auto · AWS: eu-central-1 gibi
S3_PUBLIC_URL = ayar("S3_PUBLIC_URL")          # görsellerin servis edileceği adres
S3_KLASOR = ayar("S3_KLASOR", "bostanhane/medya")

NESNE_DEPOLAMA_VAR = bool(S3_ACCESS_KEY_ID and S3_SECRET_ACCESS_KEY and S3_BUCKET)

if NESNE_DEPOLAMA_VAR:
    # custom_domain şema almaz: "https://cdn.bostanhane.com" değil "cdn.bostanhane.com"
    _acik_adres = (S3_PUBLIC_URL or "").strip().rstrip("/")
    for _on in ("https://", "http://"):
        if _acik_adres.startswith(_on):
            _acik_adres = _acik_adres[len(_on):]

    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": S3_BUCKET,
            "access_key": S3_ACCESS_KEY_ID,
            "secret_key": S3_SECRET_ACCESS_KEY,
            "endpoint_url": S3_ENDPOINT_URL or None,
            "region_name": S3_REGION,
            "signature_version": "s3v4",
            "location": S3_KLASOR,
            # R2 ve B2 ACL desteklemez; kova erişimi sağlayıcı panelinden ayarlanır.
            "default_acl": None,
            # Aynı adlı dosya yüklenirse eskisinin üzerine yazmasın.
            "file_overwrite": False,
            # Açık adres verildiyse düz URL kullan; verilmediyse imzalı (süreli)
            # URL üret — kova herkese açık olmasa da görseller panelde görünür.
            "custom_domain": _acik_adres or None,
            "querystring_auth": not bool(_acik_adres),
            "querystring_expire": 3600,
        },
    }
    MEDIA_URL = f"https://{_acik_adres}/{S3_KLASOR}/" if _acik_adres else "medya/"
else:
    MEDIA_URL = "medya/"

MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --------------------------------------------------------------------------
# Bostanhane iş kuralları
#
# Hepsi .env dosyasından okunur. Sebebi: bunlar iş kararı, kod değil.
# Teslimat ücretini değiştirmek için kodu düzeltip yeniden dağıtmak gerekmesin —
# Railway'de değişkeni değiştirip servisi yeniden başlatmak yeter.
#
# İleride yönetim panelinden mağaza bazında değiştirilebilir hale gelecek
# (Karaman'ın teslimat ücreti Beyşehir'den farklı olabilir).
# --------------------------------------------------------------------------
def sayi_ayar(anahtar, varsayilan):
    """Ortam değişkenini sayıya çevirir. Bozuk değer varsa varsayılana döner."""
    try:
        return float(ayar(anahtar, varsayilan))
    except (TypeError, ValueError):
        return float(varsayilan)


BOSTANHANE = {
    # Haftalık pazar alışverişine göre belirlendi: butik manav tek seferde
    # dolu sepet satar, kurye başına durak sayısı azalır, rota kendini çıkarır.
    "MIN_SEPET_TUTARI": sayi_ayar("MIN_SEPET_TUTARI", 500),            # TL
    "TESLIMAT_UCRETI": sayi_ayar("TESLIMAT_UCRETI", 50),               # TL
    "UCRETSIZ_TESLIMAT_ESIGI": sayi_ayar("UCRETSIZ_TESLIMAT_ESIGI", 1000),  # TL
    "PROVIZYON_TAMPON_ORANI": sayi_ayar("PROVIZYON_TAMPON_ORANI", 0.15),    # %15
    "OTOMATIK_TESLIM_ONAYI_SAAT": int(sayi_ayar("OTOMATIK_TESLIM_ONAYI_SAAT", 24)),
    "TALEP_ACMA_SURESI_SAAT": int(sayi_ayar("TALEP_ACMA_SURESI_SAAT", 24)),
}
