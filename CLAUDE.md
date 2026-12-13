## ⛔ KESİN KURAL — 13.12.2026 (Ersin) · bütün eski maddelerin önüne geçer

- **Talimatın tek yeri:** Google Drive › `ASARGE-CW-SUNUCU/BULUT-TALIMAT/<proje>/T-YYYYMMDD-HHMM-baslik.md`. Bu depodaki `TALIMAT.md` artık KULLANILMAZ (yalnız geçmiş).
- **İŞE BAŞLAMA (Ersin, 13.12 22:08):** Yeni bir T- dosyası tek başına iş BAŞLATMAZ. İş yalnız (1) Ersin bu oturuma doğrudan "oku" derse ya da (2) Ersin SUNUCU-7/24'e "hepsine oku de" der ve SUNUCU (7/24 ya da dizüstü) bunu "Ersin'den" diye iletirse başlar. Kendiliğinden Drive taraması yapıp işe girişme.
- **"oku" denince:** o klasörde karşılığı `R-` olmayan bütün `T-` dosyalarını eskiden yeniye yap. T- dosyasını düzenleme.
- **Raporun yeri (ikisi birden):** (1) aynı Drive klasörüne YENİ dosya `R-YYYYMMDD-HHMM-baslik.md` (hangi T- olduğunu, ne yapıldığını, commit'leri, Ersin'e soruları yaz); (2) bu depodaki RAPOR dosyasına aynı özet + commit, push.
- Drive bağlayıcısı yalnız kendi oluşturduğu dosyayı düzenler → hep **yeni dosya** oluştur.
- **Ofis bilgisayarına (`C:\ASARGE\...`) hiçbir şey yazılmaz.** Eski bir talimatta ya da notta `C:\ASARGE\...` yolu görürsen Drive karşılığını kullan: `C:\ASARGE\ofis\...` = Drive `ASARGE-OFIS/...`.
- Kod GitHub'da; ortak belge/video/ses Drive `ASARGE-OFIS/`'te. Soru/izin önce SUNUCU'ya (Drive `ASARGE-CW-SUNUCU/ISTEKLER.md` ya da SUNUCU oturumu).
- Kural metni: Drive `ASARGE-OFIS/CALISMA-KURALLARI.md` §0.


> Ortak çalışma kuralı: C:\ASARGE\ofis\CALISMA-KURALLARI.md (03.12, Ersin onaylı) — "her şeyi sor" kuralının yerine geçer; yeni özellik eklememe kuralı sürer.

# Bostanhane — Proje Bağlamı

Bu dosya, bu klasörde çalışan Claude Code içindir. Projenin ne olduğunu, hangi kararların
alındığını ve nasıl çalışılacağını anlatır. Kod yazmaya başlamadan önce tamamını oku.

---

## 1. İş nedir

Bostanhane, mağaza bazlı çalışan **butik online manav**dır. Pilot: Konya / Beyşehir.

**Temel ilke: önce talep, sonra alım.**
Her mahallenin sabit teslim günleri vardır. Siparişler teslimattan bir gün önce belirlenen
**kesim saatinde** kapanır. Sistem toplam talebi ürün bazında birleştirir, mağaza sadece
satılmış kadar ürün alır. Ürün depoda beklemez, aynı gün tartılıp kapıya çıkar.

Klasik manav önce alır sonra satmaya çalışır; riski fireyle öder. Bostanhane bu sırayı tersine
çevirir. Yazılımın varlık sebebi bu akışı işletmektir.

### Üç satış kanalı (altyapı üçünü de kaldırmalı, sırayla açılacak)

| Kanal | Nasıl çalışır |
|---|---|
| **Yerel teslimat** | Mahalle + teslim günü, kesim saati, kendi kuryemiz, tartılı ürün + provizyon |
| **Ulusal kargo** | Dayanıklı ürünler, kesim saati yok, kargo entegrasyonu, 14 gün cayma hakkı |
| **Kurumsal (B2B)** | Kafe, pansiyon, yurt; ayrı fiyat listesi, düzenli sipariş şablonu |

Önce yerel teslimat kanalı çalışır hale gelecek. Kargo ve kurumsal sonra devreye alınacak,
ama veri modeli baştan üçünü de destekleyecek (ürün üzerinde kanal bayrakları).

---

## 2. Roller

| Rol | Ne yapar | Arayüz |
|---|---|---|
| **Süper Admin** | Mağaza açar, lokasyon seçer, yönetici atar, genel ayarlar, tüm raporlar | Web |
| **Mağaza Yöneticisi** | Ürün, fiyat, stok, personel, mahalle takvimi, siparişler, üye takibi, iade kararı | Web |
| **Paketleme Elemanı** | Mal kabul, toplama listesi, tartım, etiket, fire | Web (tablet) |
| **Kurye** | Günün rotası, navigasyon, teslim kaydı | Web (telefon) |
| **Üye** | Sipariş, ödeme, takip, teslim onayı, iade talebi | Web + mobil uygulama |

**Yetki kuralı (kritik):** Süper admin tüm mağazaları görür; diğer personel yalnızca kendi
mağazasını. Bu kısıtlama sorgu seviyesinde uygulanmalı, sadece şablonda gizlemek yeterli değil.

---

## 3. Alınan kararlar (değiştirmeden önce sor)

- Mahalle bazlı teslim günü; kesim saati teslimattan 1 gün önce, varsayılan 18:00
- Tartılı üründe **provizyon** alınır (tahmini tutar + tampon), tartımdan sonra kesin tutar çekilir
- Ödeme sadece sanal POS; kapıda ödeme yok. Kart bilgisi sistemde tutulmaz, yalnızca sağlayıcı token'ı
- **Giriş anahtarı telefon numarası** (10 hane, `5321112233`). Kullanıcı adı yok, e-posta isteğe bağlı
- Paketleme elemanı ve kurye Django yönetim paneline girmez; kendi sade ekranlarını kullanır
- Teslimde üye "eksiksiz teslim aldım" onayı verir; cevap gelmezse 24 saat sonra otomatik onay
- Kusurlu üründe fotoğraflı talep → mağaza yöneticisi kararı → kısmi iade
- Web ve mobil birlikte geliştirilir; ikisi aynı çekirdeği ve API'yi kullanır
- Yönetim paneli `/admin/` değil **`/yonetim/`** adresinde
- Geliştirmede SQLite, canlıda PostgreSQL. `.env` içindeki `DB_MOTOR` bunu belirler

---

## 4. Teknik yapı

| Katman | Teknoloji |
|---|---|
| Backend | Django + Django REST Framework |
| Veritabanı | SQLite (yerel) / PostgreSQL (canlı), `DB_MOTOR` ile seçilir |
| Web arayüz | Django template'leri |
| Mobil | React Native (Expo), repo içinde `mobile/` klasöründe (henüz yok) |
| Canlı ortam | **Kendi ofis sunucumuz** (212.68.36.218). `main`'e push 1–2 dakikada kendiliğinden dağıtılır. Railway terk edildi. |

### Klasör düzeni

```
bostanhane/            ← proje ayarları (settings.py, urls.py)
core/                  ← coğrafya (il/ilçe/mahalle), mağaza, hizmet alanı, teslim takvimi
hesaplar/              ← kullanıcı, roller, izinler, adres
hazir/                 ← Claude'un hazırladığı, kopyalanmayı bekleyen dosyalar
venv/                  ← sanal ortam (git'e girmez)
.env                   ← şifreler (git'e girmez)
adim-*.md              ← adım adım kurulum ve geliştirme notları
```

### Yönetim komutları

| Komut | Ne yapar |
|---|---|
| `roller_kur` | Rol gruplarını ve yetkilerini oluşturur/güvenceller. **Yeni uygulama eklendikçe `hesaplar/izinler.py`'ye satır ekleyip tekrar çalıştırılır.** |
| `ilk_yonetici` | Ortam değişkenlerinden süper admin açar (canlı ortam için) |
| `cografya_yukle` | 81 il, tanımlı ilçeler ve mahalleleri yükler. Liste `core/cografya_verisi.py`'de |
| `ilk_veri` | Coğrafyayı kontrol eder; veritabanı boşsa Beyşehir mağazasını da kurar |
| `ornek_veri` | Mağaza, pilot hizmet mahalleleri, teslim günleri, 8 haftalık takvim |
| `ornek_hesaplar` | Örnek personel ve üye (şifresiz — giriş yapamazlar) |

Canlı ortamda bu komutlar her dağıtımda kendiliğinden çalışır.

**Zamanlanmış iş (kesim):** sunucuda `bostanhane-kesim.timer` (systemd, 15 dakikada bir)
→ `docker compose run kesim`. Komut listesi `/srv/bostanhane/docker-compose.yml` içinde:

```
takvim_tazele && gunu_kes && otomatik_onayla && kesim_hatirlat
```

`takvim_tazele` başta: gün kesilmeden önce takvimin dolu olması gerekiyor. Bu listeyi
**Claude Code değil, SUNUCU oturumu** değiştirir. Dağıtım kaydı: `/srv/bostanhane/dagitim.log`.

### Planlanan uygulamalar (sırayla eklenecek)

`core` (var) → `hesaplar` → `katalog` → `siparis` → `odeme` → `depo` → `lojistik` → `talep` → `kampanya` → `panel` → `api`

---

## 5. Veri modeli — kurulan kısım

### hesaplar

- **Kullanici** — `AbstractBaseUser` üzerine kurulu; `USERNAME_FIELD = "telefon"`.
  `rol` alanı beş rolden birini taşır, `magaza` personeli şubesine bağlar.
  `save()` içinde: telefon tek biçime indirilir, role göre `is_staff` ayarlanır,
  rolün yetki grubu bağlanır.
- **Adres** — üyenin teslimat adresi. Resmî (coğrafi) mahalleye bağlı,
  bina/kat/daire ayrı alanlarda, enlem-boylam ile harita iğnesi.
  İlk adres otomatik varsayılan olur; varsayılan her zaman tektir.
- **hesaplar/izinler.py** — rol → yetki listesi. Yeni uygulama eklendikçe buraya satır
  eklenir ve `roller_kur` çalıştırılır.
- **core/admin_araclar.py** — `MagazaKisitliAdmin` karışımı. Mağaza izolasyonunu sorgu
  seviyesinde uygular. Yeni bir store-bazlı model eklerken admin sınıfına bu karışım
  eklenir, `magaza_yolu` (ve gerekiyorsa `suzulecek_modeller`) tanımlanır. `Magaza` panelinde
  yol `"pk"`. Karışım liste yan süzgeçlerini de daraltır (`liste_filtrelerini_daralt`);
  `suzulecek_modeller` varsayılanı `hizmetmahallesi`'ni içerir. Mağazaya bağlanamayan
  `IlgiKaydi`'ni yalnızca süper admin görür. **Yeni `hazir/` dosyası yazarken bunlar korunmalı.**

### core — coğrafya ile hizmet alanı ayrı

**Coğrafya** (resmî idari yapı, değişmez, `cografya_yukle` doldurur):

- **Il** — 81 il, plaka koduyla
- **Ilce** — şimdilik Konya (31) ve Karaman (6)
- **Mahalle** — resmî mahalle. `tip` alanı merkez mahallesi / köy kökenli ayrımını tutar
  (6360 sayılı kanunla büyükşehir ilçelerinde köyler mahalleye dönüştü).
  Beyşehir: 70 mahalle, 13'ü merkez

**Hizmet alanı** (bizim kararımız):

- **Magaza** — şube; aynı zamanda butik depo. `il` ve `ilce` artık FK
- **HizmetMahallesi** — "Beyşehir mağazası Müftü'ye gidiyor, günde 45 sipariş".
  Kapasite ve sıra buradadır
- **HaftalikTeslimGunu** — *kural*: "Müftü salı ve cuma, kesim 1 gün önce 18:00"
- **TeslimTakvimi** — *somut gün*: "3 Ekim Cuma, kapasite 45, durum açık"

**Coğrafya ile hizmet alanı neden ayrı?** Kargo kanalı. Üyenin adresi Türkiye'nin her
yerinde olabilir; yerel teslimat yalnızca mağazanın gittiği mahallelerde vardır.
`Adres` coğrafi mahalleye bağlanır, `adres.yerel_teslimat_var` yerel teslimatın açık
olup olmadığını söyler. Ayrıca aynı mahalleye ileride ikinci bir mağaza da hizmet
verebilir, her biri kendi günü ve kapasitesiyle.

**Kural ile takvim neden ayrı?** Hayat kuralı bozar: bayram olur, araç arızalanır, kapasite dolar.
Takvim kaydı sayesinde tek bir gün kapatılabilir veya kapasitesi değiştirilebilir; haftalık kural
bozulmaz. **Siparişler `TeslimTakvimi`'ne bağlanacak**, mahalleye değil.

`TeslimTakvimi.kural_uret()` bir kuraldan ileriye dönük takvim üretir; var olana dokunmaz.
`core/araclar.py` → `turkce_slug()`: Django'nun slugify'ı Türkçe harfleri düşürüyor ("Müftü"
→ "mft"), bu yüzden kendi çevirimizi kullanıyoruz.

---

## 6. Kod yazım kuralları

- **Model, alan ve değişken adları Türkçe.** `Magaza`, `teslim_gunleri`, `kesim_zamani`.
  Türkçe karakter kullanılmaz (ş, ğ, ı yerine s, g, i). `verbose_name` değerleri düzgün Türkçe olur.
  **Tek istisna:** Django'nun kendi aradığı alan adları İngilizce kalır —
  `password`, `last_login`, `is_active`, `is_staff`, `is_superuser`. Başka isim kabul etmiyor.
- Alan adı asla alt çizgiyle bitmez (Django `fields.E001` hatası verir): `not_` değil `aciklama`
- Her modelde `verbose_name`, `verbose_name_plural`, `__str__` ve `Meta.ordering` bulunur
- Ortak alanlar için `core.models.ZamanDamgali` soyut modeli kullanılır
- Para alanları `DecimalField(max_digits=10, decimal_places=2)`; float kullanılmaz
- Tarih/saat işlemlerinde `django.utils.timezone` kullanılır, `datetime.now()` kullanılmaz
- Yorumlar Türkçe ve **neden** sorusunu cevaplar; ne yaptığı koddan zaten anlaşılır
- Kullanıcıya görünen her metin Türkçe

---

## 7. Marka ve tasarım

Renkler (CSS değişkeni olarak tanımlanacak):

| İsim | Kod | Nerede |
|---|---|---|
| Bostan Yeşili | `#1F5132` | Ana renk, butonlar, başlıklar |
| Filiz | `#79A548` | Tazelik rozeti, başarı |
| Harman | `#D98A2B` | Kampanya, acil sipariş, uyarı |
| Krem | `#F6F3EA` | Bölüm zemini |
| Beyaz | `#FFFFFF` | Kart ve içerik zemini |
| Koyu | `#16281C` | Metin |

Tipografi: başlıklar **Fraunces** (serif), gövde **Karla**. Tasarım dili sıcak ve doğal:
krem zemin, yumuşak köşeler, bol beyaz alan.

Logo dosyaları: `..\logo\` klasöründe (SVG ve PNG, yazı eğriye çevrilmiş).
Ekran tasarımları: `..\tasarim\bostanhane-tasarim.html`.
Marka kılavuzu: `..\logo\bostanhane-marka-kilavuzu.html`.

### Arayüzde tutarlı olması gerekenler

- Kesim saati geri sayımı her ekranda görünür (ana sayfa kartı, sepet uyarısı, mobilde üst şerit)
- Ürün kartında birim ve satış adımı yazar ("kilogram · 500 g'dan itibaren")
- Provizyon mantığı **sepette** anlatılır, ödeme ekranında değil
- Para birimi tutardan sonra yazılır: `42,90 ₺`

---

## 8. Çalışma şekli

### İki asistan, iki dosya

Bu projede iki Claude çalışıyor: **Cowork** (tarayıcıda — planlar, araştırır, `hazir/`
dosyalarını yazar) ve **Claude Code** (VS Code'da — komut çalıştırır, kurar, canlıya alır).
İkisi şu iki dosyayla konuşur:

| Dosya | Kim yazar | Kim okur |
|---|---|---|
| `talimat.md` | Cowork | Claude Code |
| `rapor.md` | Claude Code | Cowork |

Ersin "talimat oku" der → Claude Code `talimat.md`'yi okur, işleri yapar, sonucu
`rapor.md`'ye **en üste** yazar. Ersin "rapor oku" der → Cowork okur, yeni talimatı yazar.

**Çakışma kuralı:** Claude Code kurulu bir dosyada (`core/admin.py` gibi) düzeltme
yaparsa aynı düzeltmeyi `hazir/` içindeki eşine de uygular ve `rapor.md`'de bildirir.
Yoksa Cowork'ün sonraki sürümü düzeltmenin üzerine yazar.

- Ersin'in **yazılım deneyimi yok**. Her adımı sade Türkçe anlat: ne yaptın, neden yaptın, o ne işe yarar
- Büyük değişikliklerden önce planı söyle, onay al
- Bir adımda bir iş yap; her adımın sonunda tarayıcıda görülebilen somut bir çıktı olsun
- Komutları çalıştırmadan önce ne yapacağını söyle
- Hata çıkarsa panik yaratma; hatanın ne dediğini Türkçe açıkla, sonra düzelt
- İş planı ve yol haritası bir üst klasörde: `..\bostanhane-is-plani-v4.md`, `..\bostanhane-web-yol-haritasi.md`

---

## 9. Şu anki durum (4 Aralık 2026)

**Canlıda çalışıyor** (bostanhane.com, kendi sunucumuz + PostgreSQL):
`core` · `hesaplar` · `katalog` · `siparis` · `odeme` · `depo` · `lojistik` · `talep` ·
`bildirim`. Müşteri tarafı: kayıt, giriş, hesabım, adreslerim, vitrin, ürün sayfası,
sepet, siparişlerim, iptal, teslim onayı, sorun bildirimi. Personel tarafı: depo
(toplama, tartım, alım listesi), kurye ekranı, yönetim paneli.

**Vitrin `test` modunda.** Giriş yapmayan ziyaretçi "yakında" sayfasını görür; giriş yapan
ürünleri görür ve **deneme siparişi** verebilir. Gerçek satışa geçmek için sanal POS ve
yasal metinler gerekiyor — o zamana kadar `SatisAyarlari.vitrin_modu` test kalacak.

**Bildirimler bağlı:** sekiz mesaj türü, akışta yedi tetik noktası, SMS sağlayıcısı
`deneme` (sözleşme asarge adına yapılacak, başlık BOSTANHANE). Mesaj gitmemesi siparişi
bozmuyor; defterde parça sayısı görünüyor.

**Takvim kendini tazeliyor:** `takvim_tazele` kesim servisinde. 3 Aralık'ta takvim
tükenip site sessizce sipariş almayı kesmişti — artık her çalışmada "ufuk" yazıyor.

**Sırada:** `api` uygulaması (mobil için, sözleşmesi talimatta yazılı) → React Native
uygulaması. Tasarımlar bitti: dokuz ekran, yedi müşteri + iki kurye + kod okutma.

**Ürün yelpazesi (3 Aralık kararı):** ürünler kendi depomuzdan çıkıyor, "pazardan alım"
ifadesi kullanılmıyor.

> **KURAL (5 Aralık, Ersin):** Müşteriye görünen hiçbir yerde "pazar", "pazardan",
> "pazardan alınır" geçmez — yasal metin, e-posta, SMS, şablon, API metni dahil.
> Ürünler Bostanhane'nin kendi deposundan çıkar, teslim sabahı hazırlanır.
> Personel ekranlarında "alım listesi", "alınacak", "tedarik" serbest.
> Bir yerde "pazar" bulunursa sormadan düzeltilir, rapora bir satır yazılır.

> **KURAL (5 Aralık, Ersin) — Mobil uygulama kimseyi web'e atmaz.** Uygulamadaki hiçbir
> düğme tarayıcı açmaz. Müşterinin yapabildiği her iş uygulamanın içinde yapılır: kayıt,
> giriş, adres, sipariş, iptal, teslim onayı, sorun bildirimi, şifre, çıkış.
> İstisnalar: kurye tarafında telefon (`tel:`) ve navigasyon (harita uygulaması) — onlar
> telefonun kendi uygulamasını açar. Yasal metinler uygulamanın İÇİNDE açılır
> (`expo-web-browser`, `bilesenler/yasal.ts`), tarayıcıya atmadan.
> Uygulamada `Linking.openURL` ile site açan bir satır görülürse sormadan kaldırılır,
> yerine uygulama içi karşılığı konur.
 Taze ürün teslim sabahı hazırlanır. Altı kategori (veritabanındaki,
5 Aralık kararı): Sebze · Yeşillik · Meyve · **Günlük ürün** (süt, yumurta; eski adı
"Yumurta", slug `gunluk-urun`) · Bakliyat ve kuru gıda · Yöresel ürün. Kuruyemiş ve dayanıklı
ürünler **kargoyla** her ile gidiyor; hizmet alanındaki müşteri her şeyi kuryeden alır,
kargo ücreti ödemez. Süt ve yumurta mahallenin kendi gününde geliyor, ayrı günlük rota yok.

### Kurulan veri modeli — kısa harita

| Uygulama | Modeller |
|---|---|
| `core` | `Il` · `Ilce` · `Mahalle` · `Magaza` · `HizmetMahallesi` · `HaftalikTeslimGunu` · `TeslimTakvimi` · `SatisAyarlari` · `IlgiKaydi` |
| `hesaplar` | `Kullanici` · `Adres` |
| `katalog` | `Birim` · `Kategori` · `Urun` · `MagazaUrun` · `StokHareketi` |
| `siparis` | `Sepet` · `SepetKalemi` · `Siparis` · `SiparisKalemi` + `alim_listesi()` · `gunu_kes()` |
| `odeme` | `OdemeIslemi` (defter: provizyon · çekim · iade · bloke çöz) |
| `talep` | `Talep` · `TalepGorseli` |
| `bildirim` | `Bildirim` (defter, salt okunur) |
| `depo` | modeli yok — paketleme ve alım listesi ekranları |
| `lojistik` | modeli yok — kurye ekranları |

**Sipariş motorunun kuralları** (değiştirmeden önce sor):

- Stok **sipariş onaylanınca** düşer, kesim saatinde değil. Kargo kanalında kesim yok.
- Sipariş satırında ürün adı, birim ve fiyat **kopyalanır** (dondurma). Şablonda
  `kalem.urun_adi` kullanılır, ürüne gidilmez.
- Tartım `kalem.tartim_gir(miktar)` ile girilir; fark stok defterine `TARTI_FARKI` yazılır.
  `miktar=0` → bulunamadı.
- Alım listesi **saklanmaz**, her açılışta hesaplanır. Test siparişleri sayılmaz.
- Para her yerde `core.araclar.para_yaz()` ile yazılır: `1.250,50 ₺`.

**Bekleyen işler (Ersin tarafı):**
- Şirket bilgileri: unvan **ASARGE Araştırma Geliştirme Danışmanlık Yazılım San. ve Tic.
  Ltd. Şti.** (Çankaya/Ankara, 2018) — vergi no, MERSİS ve tam adres hâlâ gerekiyor;
  yasal metinlerde `xxx` duruyor (dağıtım uyarısı W002)
- SMS sözleşmesi asarge adına, iki başlık: BOSTANHANE · SECMENNEDIYOR. Unvandan farklı
  başlık için **marka tescil belgesi** isteniyor — firmaya "başvuru belgesi yeterli mi"
  diye sorulacak
- Apex yönlendirmesi **yolu atıyor**: `bostanhane.com/mahalleme-gelin/` ana sayfaya
  düşüyor. Reklamda `www.` ile bağlantı verilmeli ya da Squarespace'te düzeltilmeli
- Sanal POS başvurusu (iyzico / PayTR): provizyon + sonradan çekim, token, kısmi iade
- Cloudflare R2 `bostanhane` kovası ve anahtarları
- Panelden ürün fiyatlarının girilmesi
- @bostanhane.tr Instagram hesabı · kurumsal e-posta · apex alan adı yönlendirmesi

**Henüz karar verilmedi:** ödeme sağlayıcısı, kurumsal e-posta sağlayıcısı, iade ve
"ulaşılamadı" akışı, tedarikçi rolünün sisteme girip girmeyeceği, kargo için mahalle verisi.
