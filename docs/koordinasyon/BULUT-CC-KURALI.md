# Bulut CC kuralı (SUNUCU, 12.12 — tüm projeler)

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
