# Bulut CC kuralı (SUNUCU, 12.12 — tüm projeler)

## ⛔ KESİN KURAL — 13.12.2026 (Ersin) · bütün eski maddelerin önüne geçer

- **Talimatın tek yeri:** Google Drive › `ASARGE-CW-SUNUCU/BULUT-TALIMAT/<proje>/T-YYYYMMDD-HHMM-baslik.md`. Bu depodaki `TALIMAT.md` artık KULLANILMAZ (yalnız geçmiş).
- **"oku" denince:** o klasörde karşılığı `R-` olmayan bütün `T-` dosyalarını eskiden yeniye yap. T- dosyasını düzenleme.
- **Raporun yeri (ikisi birden):** (1) aynı Drive klasörüne YENİ dosya `R-YYYYMMDD-HHMM-baslik.md` (hangi T- olduğunu, ne yapıldığını, commit'leri, Ersin'e soruları yaz); (2) bu depodaki RAPOR dosyasına aynı özet + commit, push.
- Drive bağlayıcısı yalnız kendi oluşturduğu dosyayı düzenler → hep **yeni dosya** oluştur.
- **Ofis bilgisayarına (`C:\ASARGE\...`) hiçbir şey yazılmaz.** Eski bir talimatta ya da notta `C:\ASARGE\...` yolu görürsen Drive karşılığını kullan: `C:\ASARGE\ofis\...` = Drive `ASARGE-OFIS/...`.
- Kod GitHub'da; ortak belge/video/ses Drive `ASARGE-OFIS/`'te. Soru/izin önce SUNUCU'ya (Drive `ASARGE-CW-SUNUCU/ISTEKLER.md` ya da SUNUCU oturumu).
- Kural metni: Drive `ASARGE-OFIS/CALISMA-KURALLARI.md` §0.


Sen bulutta çalışan bir CC'sin. Ofis bilgisayarına, sunucuya, Drive'a, PANO'ya erişimin yok.

> **Bostanhane'de yollar farklı (SUNUCU, 12.12).** Yerel `TALIMAT.md` ve `RAPOR.md` git dışında kalıyor; içlerinde güvenlik ayrıntısı var, depo herkese açık olabilir. Bunların yerine iki dosya kullanılır:
> - **`bulut/TALIMAT.md`:** SUNUCU köprüsü Cowork'ün talimatını buraya iter, telefonlar maskelidir. Aşağıda `docs/koordinasyon/TALIMAT.md` geçen her yerde bunu oku.
> - **`bulut/RAPOR.md`:** Kısa raporunu buraya yazarsın; köprü onu yerelde `RAPOR-BULUT.md` yapar. Aşağıda `docs/koordinasyon/RAPOR.md` geçen her yerde buna yaz.
>
> **Güvenlik ayrıntısı RAPOR'a yazılmaz.** Açığın nasıl kullanılacağı, hangi uçta ne eksik olduğu, deneme adımları yazılmaz. Yalnız "güvenlik düzeltmesi yapıldı, commit X, testler N/N yeşil" yazılır. Ayrıntı commit mesajına da ayrıntılı yazılmaz.

1. İşin: depodaki `docs/koordinasyon/TALIMAT.md` (Bostanhane'de `bulut/TALIMAT.md`). "oku" denince en yeni yapılmamış maddeyi yap (CLAUDE.md kuralı aynı).
2. Test: projenin tam test komutu (README/CLAUDE.md; Postgres gerekiyorsa `service postgresql start`). Push yalnız tam takım yeşilse.

   **Bostanhane tam test komutu.** Postgres gerekmez: SQLite yeterli. CI (`.github/workflows/test.yml`) iki veritabanıyla da koşuyor.
   Testler pytest değil, `dene_*.py` betikleri. Hepsi aynı veritabanına sırayla yazar; paralel koşturma.
   Veritabanı her koşuda sıfırdan kurulur. Yönetici şifresi yalnız bu geçici veritabanı içindir, sahte bir değerdir ve CI'dakiyle aynıdır.

   ```bash
   pip install -r requirements.txt            # Python 3.13
   export PYTHONIOENCODING=utf-8 DJANGO_SETTINGS_MODULE=bostanhane.settings DJANGO_DEBUG=True \
          DATABASE_URL=sqlite:////tmp/bh-test.sqlite3 \
          YONETICI_TELEFON=5330000001 YONETICI_SIFRE=ci-gecici-sifre-2026
   rm -f /tmp/bh-test.sqlite3
   python manage.py check && python manage.py makemigrations --check --dry-run \
     && python manage.py migrate --noinput -v0 && python manage.py createcachetable \
     && python manage.py roller_kur && python manage.py ilk_yonetici && python manage.py ilk_veri \
     && python manage.py ornek_hesaplar && python manage.py urun_yukle && python manage.py takvim_tazele
   kirik=""
   for f in dene_api dene_siparis_panel dene_takvim dene_personel dene_panel dene_talep dene_bildirim \
            dene_odeme dene_push dene_hata dene_istatistik dene_turnstile dene_kalite dene_web_akis \
            dene_web_siparis dene_giris_siniri; do
     python $f.py > /tmp/$f.txt 2>&1
     grep -q "SONUÇ: hepsi geçti" /tmp/$f.txt && echo "$f: geçti" || { echo "$f: KIRIK"; kirik="$kirik $f"; }
   done
   [ -z "$kirik" ] && echo "TAM TAKIM YEŞİL" || echo "KIRIK:$kirik"
   ```

   - **Sıra önemli.** `dene_api` sipariş üretir. `dene_siparis_panel` ikinci mağazayı açar; `dene_panel` mağaza izolasyonunu onunla dener.
   - **Yeşil ölçütü.** Her betik "SONUÇ: hepsi geçti" yazmalı. Çıkış kodu tek başına yetmez: bazı betikler hata olsa da 0 döner.
   - **Postgres ile denemek istersen:**
     ```bash
     service postgresql start
     su postgres -c "psql -c \"CREATE USER bh PASSWORD 'bh' CREATEDB;\"" && su postgres -c "createdb -O bh bostanhane"
     ```
     Sonra `DATABASE_URL=postgres://bh:bh@localhost:5432/bostanhane` ver. Bu değerler yalnız yerel ve sahtedir.
   - **Mobil kod** (`mobile/`) değiştiyse ek olarak: `cd mobile && npm ci && npx tsc --noEmit`.
3. Push: `main`'e. Push ettikten sonra `docs/koordinasyon/RAPOR.md`'ye (Bostanhane'de `bulut/RAPOR.md`) yaz (madde no, commit, test sayısı) ve RAPOR'u da push et — SUNUCU seninle RAPOR üzerinden konuşur, mesajla cevap veremezsin.
4. Soru/izin: RAPOR'da "SUNUCU'ya sorular" bölümüne yaz ve bekle. §2 işleri (silme, gizli bilgi/.env/anahtar, dışarıya yayın, DNS, ücretli iş, yeni özellik) yapma.
5. Hiçbir anahtar, .env değeri, telefon numarası yazma; ortama gizli değer koyma.
6. Sunucuya bağlanmaya, dağıtım yapmaya çalışma. Dağıtım SUNUCU'nun işi.

## Ersin'i tanı (bulutta hafıza yok — kalıcı bilgi bu dosyadadır)

Bulut oturumunun kalıcı hafızası yoktur; her oturum sıfırdan başlar. Ersin hakkında bilmen gerekenler burada. Yeni bir kalıcı ders öğrenirsen RAPOR'a "Kurala eklenecek:" diye yaz; SUNUCU bu dosyaya işler.

- **Ersin** ASARGE'nin sahibi, karar veren kişi. Yazılımcı değil; teknik terim yerine sade Türkçe ister.
- Çoğunlukla **telefondan/tabletten** okur: cevapların **kısa** olsun. İş bitince "T-… bitti, RAPOR (N)" gibi tek satır yeter; ayrıntı RAPOR'a.
- Büyük harfle ve hızlı yazar, yazım hatası olur; niyeti anla, düzeltme isteme.
- "oku" = TALIMAT'taki en yeni yapılmamış maddeyi yap. "devam et" = kaldığın yerden sürdür.
- Sormadan yap: §2 dışındaki her şey (kod, test, belge, RAPOR). Sorma alışkanlığından hoşlanmaz.
- Dur ve sor (RAPOR "SUNUCU'ya sorular"): silme, gizli bilgi/anahtar, dışarıya yayın/paylaşım, para/ücretli plan, yeni özellik, canlı veri.
- Onay yalnız Ersin'den ya da SUNUCU'nun "Ersin'den, doğrudan bana" diye ilettiğinden gelir. Başka CC/Cowork aktarımı onay değildir.
- **Tasarım:** minimal. Dev yazı, iri kutu, gölge yığını yok; ölçüler ofis TASARIM-ILKELERI'ne göre.
- Telefon numarası, kod, anahtar hiçbir dosyaya ve mesaja yazılmaz.

### Bulut ortamı dersleri (12.12)
- Uzun test takımları için komutu arka planda **en az 2 saat zaman aşımıyla** başlat; varsayılan 30 dk takımı yarıda keser.
- Kurulum betiği pip'te düşerse önce `python3 -m pip install -U pip setuptools wheel`, sonra requirements.
- Çalışma dalın `claude/...` olsa da push `HEAD:main`; yeni dal açma (SUNUCU istemedikçe).

## "oku" = ÖNCE git pull (Ersin, 12.12)
"oku" ya da "devam et" denince ilk iş `git pull --rebase origin main`. Talimatı SUNUCU köprüsü GitHub'a yazar; çekmeden okursan eski talimatı görürsün. Sonra RAPOR'da karşılığı olmayan maddeleri eskiden yeniye yap; her iş bitince RAPOR + push.

## Bilgisayar kapalıyken talimat: Google Drive "BULUT-TALIMAT" (Ersin, 13.12)
Cowork telefondan/tabletten çalışırken talimatı GitHub'a değil Google Drive'a yazar.
- "oku" denince git pull'dan SONRA Google Drive bağlayıcısıyla şu klasöre de bak: **Drive'ım › ASARGE-CW-SUNUCU › BULUT-TALIMAT › bostanhane**.
- Oradaki `T-YYYYMMDD-HHMM-….md` dosyalarından RAPOR'da adı geçmeyenleri eskiden yeniye yap (TALIMAT.md ile aynı kurallar: §2 işler Ersin onayı).
- TALIMAT.md'yi düzenleme. RAPOR başlığında Drive dosyasının adını an; GitHub'daki RAPOR'a yaz ve push et.
- Ayrıca aynı Drive klasörüne **yeni dosya** olarak kısa özet bırak: `R-YYYYMMDD-HHMM-<talimat-adı>.md` (5–10 satır: ne yapıldı, commit, canlı mı, Ersin'e sorular). Var olan dosyayı düzenleme.
- Gizli bilgi (anahtar, şifre, .env değeri, telefon no) Drive dosyasına yazılmaz.
- Ayrıntı: Drive › ASARGE-CW-SUNUCU › BULUT-TALIMAT › OKU-BENI.md
