"""Her yanıta Permissions-Policy başlığı ekler.

Neden: site kamera, mikrofon, konum, ödeme API'si ya da USB kullanmıyor; tarayıcıya
bunları baştan kapatmak, sayfaya sızan üçüncü taraf kodun da bunlara erişmesini önler.
Django'nun hazır ayarı yok, bu yüzden küçük bir ara katman.
"""

POLITIKA = "camera=(), microphone=(), geolocation=(), payment=(), usb=()"


class IzinPolitikasiMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        yanit = self.get_response(request)
        yanit.headers.setdefault("Permissions-Policy", POLITIKA)
        return yanit
