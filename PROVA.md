# Bostanhane — Uçtan Uca Prova

Bu provada kendine bir sipariş verip onu baştan sona yürüteceksin: fiyat gir → sipariş ver →
günü kes → tart → kuryeyle teslim et → müşteri olarak onayla ve sorun bildir → yönetici olarak
iade et. Yaklaşık **45 dakika** sürer.

**Gerçek para hareketi yok.** Site deneme modunda; kart, bloke ve iade hepsi "deneme". Verilen
sipariş "DENEME" olarak işaretlenir, raporlara ve alım listesine girmez.

Her adımın altında **"Görmen gereken"** var. Gördüğün şey farklıysa bir hata var demektir:
ekranın görüntüsünü al (Windows + Shift + S) ve Claude Code'a hangi adımda olduğunu yazıp
"son ekran" de.

> **2 Aralık notu — bildirimler artık bağlı.** Bu liste bildirim katmanı yazılmadan önce
> hazırlanmıştı. Artık akışın altı yerinde müşteriye mesaj gidiyor. Deneme modunda mesaj
> hiçbir yere **gönderilmiyor**, ama defterde "gönderildi" diye yazılıyor ve metni
> görünüyor — yani provada mesajların ne yazdığını okuyabilirsin. **11. adım** bunun için
> eklendi; akış sırasında beklenen mesajlar ilgili adımların altında duruyor.

---

## Hazırlık — iki pencere

İki ayrı kişi olacaksın: **yönetici** (sen) ve **müşteri**. İkisi aynı pencerede olamaz.

- **Normal Chrome penceresi = yönetici.** Burada kendi hesabınla gir.
- **Gizli pencere = müşteri.** Chrome'da `Ctrl + Shift + N`. Burada yeni bir müşteri hesabı açacaksın.

Müşteri hesabı için **senin numarandan farklı** bir cep numarası lazım (ikinci hattın, eşinin ya da
bir yakınının numarası). SMS gönderilmiyor, numaraya bir şey gitmez; sadece "bu numara kayıtlı mı"
kontrolü için farklı olmalı.

---

## 1. Yönetici girişi
**Pencere:** normal · **Hesap:** senin (süper admin)

1. `www.bostanhane.com/yonetim/` adresine git.
2. Telefon: `5330317288`, kendi şifren → **Giriş yap**.

**Görmen gereken:** "Bostanhane Yönetimi" başlıklı panel; solda CORE, KATALOG, SİPARİŞ, ÖDEME, TALEP…

---

## 2. Ürünlere fiyat gir
**Pencere:** normal (yönetici)

Vitrinde ürün görünmesi için fiyatı olmalı ve "satışta" işaretli olmalı. Üç ürün yeter:

1. **KATALOG → Ürünler**.
2. Her ürün için satırdaki **düzenle** düğmesine bas, fiyatı yaz, **satışta** kutusunu işaretle:
   | Ürün | Fiyat |
   |---|---|
   | Domates | `32,90` |
   | Süzme çiçek balı (850 g) | `450` |
   | Maydanoz | `15` |
3. Sayfanın en altındaki **Kaydet**'e bir kez bas.

**Görmen gereken:** Üstte yeşil mesaj: *"3 ürünün fiyatı kaydedildi, 3 ürün satışa açıldı (Bostanhane Beyşehir)."*
Satırlarda `32,90 ₺ / kg · ✓ satışta` gibi yazılar.

---

## 3. Müşteri olarak sipariş ver
**Pencere:** gizli (müşteri)

**3a. Üye ol**
1. `www.bostanhane.com/kayit/`
2. Telefon (farklı numara), ad soyad, şifre (iki kez). İki onay kutusunu işaretle (aydınlatma metni,
   kullanım koşulları). Kampanya kutusu isteğe bağlı. → **Üye ol**.

**Görmen gereken:** *"Hoş geldiniz, …! Teslim gününüzü görmek için bir adres ekleyin."* ve adres formu.

**3b. Adres**
1. Başlık `Ev`, İl Konya, İlçe Beyşehir, Mahalle **Müftü**.
2. Mahalleyi seçince yeşil kutu çıkmalı: *"Müftü Mahallesi'ne kurye gidiyor. Teslim günü: …"*
3. Açık adres yaz → **Adresi kaydet**.

**3c. Sepet**
1. Üst menüden **Ürünler** (telefonda alttaki 🥬).
2. Domates: miktarı **1,5 kg** yap (+ düğmesi) → **Sepete ekle**. Bal: 1 kavanoz → **Sepete ekle**.
   Maydanoz: 1 demet → **Sepete ekle**.
3. Üstten **Sepet**'e git.

**Görmen gereken (sepet):**
- Ürünler 514,35 ₺ · Teslimat 50,00 ₺ · **Toplam (tahmini) 564,35 ₺**
- Kesim şeridi en üstte: *"Müftü · teslimat {tarih} — Kesime … kaldı"*
- "Tartılı ürünlerde ödeme nasıl olur?" kutusu: **Kartta bloke edilecek 571,75 ₺**
- Adres "Ev · Müftü" ve teslim günü seçili.

**3d. Sipariş**
1. **Ön Bilgilendirme Formu'nu okudum** ve **Mesafeli Satış Sözleşmesi'ni kabul ediyorum** kutularını işaretle.
2. **Deneme siparişi ver**.

**Görmen gereken:** *"Deneme siparişiniz alındı: BH-2026-00000X. Kartınızda 571,75 ₺ bloke edildi (deneme —
gerçek para hareketi yok)…"* ve sipariş sayfası. **Sipariş numarasını not al.**

**Gidecek bildirim:** `[DENEME] BH-2026-00000X alındı. Kartınızda 571,75 ₺ bloke edildi. Bostanhane`

---

## 4. Günü kes
**Pencere:** normal (yönetici)

Kesim normalde teslimattan bir gün önce 18.00'de kendiliğinden yapılır (her 15 dakikada çalışan servis).
Provada beklememek için erken keseceksin.

1. `www.bostanhane.com/depo/` (ya da sitede **Hesabım → Depo ekranı**).
2. Siparişin teslim tarihinin altında **Müftü** kartı → tıkla.
3. **Erken kes (yönetici)** → onay penceresinde **Tamam**.

**Görmen gereken:** *"Gün kesildi: 1 sipariş toplamaya açıldı."* Siparişin yanında **Kesildi** etiketi.

**Gidecek bildirim:** `[DENEME] Siparişiniz kesinleşti. {tarih} Müftü teslimatı. Bostanhane`

---

## 5. Alım listesi
**Pencere:** normal · aynı gün sayfası

1. **Günün alım listesi**'ne bas.

**Görmen gereken:** Liste **boş** ve *"1 deneme siparişi bu listeye dahil edilmedi"* notu. **Bu doğru:** deneme
siparişleri hale gidecek listeye girmiyor. Gerçek siparişte burada Domates 1,5 kg, Bal 1 kavanoz,
Maydanoz 1 demet yazacak.

---

## 6. Toplama ve tartım
**Pencere:** normal · gün sayfasına geri dön

1. Siparişin satırına (müşterinin adı) tıkla → toplama ekranı.
2. **Domates** kutusuna `1,43` yaz → **Kaydet**. (Tartı 1,5 kg yerine 1,43 kg gösterdi diyelim.)
3. **Bal** kutusunda `1` yazıyor → **Kaydet**.
4. **Maydanoz** → **Bulunamadı** → onay.
5. En alttaki turuncu **Sipariş hazır**.

**Görmen gereken:**
- Tartılan satırlar yeşil, maydanoz kırmızı ("Bulunamadı — müşteriden çekilmeyecek").
- Hazırdan sonra iki mesaj: *"… hazır. Kesin tutar: 547,05 ₺"* ve *"Karttan 547,05 ₺ çekildi."*

**Gidecek bildirim:** `[DENEME] Maydanoz bulunamadı, 15,00 ₺ düşüldü. Bostanhane`
— bulunamayan üç ürün olsaydı da **tek** mesaj giderdi, kalem kalem değil.

---

## 7. Kurye teslimatı
**Pencere:** normal · gün sayfası

1. **Kurye ekranında aç**.
2. **Yola çıktım (1 paket)**.
3. Müşterinin adına tıkla.

**Görmen gereken:** Büyük telefon numarası (dokununca arar), adres, **Haritada aç**, tutar 547,05 ₺,
"Kapıda ödeme alınmaz", *"Maydanoz: bulunamadı — müşteriye söyleyin"*.

4. **✓ Teslim ettim**.

**Görmen gereken:** *"… — teslim edildi."*

**Gidecek iki bildirim:** yola çıkışta `[DENEME] BH-2026-00000X yola çıktı. Bostanhane`,
teslimde `[DENEME] BH-2026-00000X teslim edildi. Çekilen: 547,05 ₺. Bostanhane`

---

## 8. Müşteri: teslim onayı ve sorun bildirimi
**Pencere:** gizli (müşteri)

1. **Hesabım → Siparişlerim** → siparişe tıkla.

**Görmen gereken:**
- *"Kartınızdan 547,05 ₺ çekildi, 24,70 ₺ kartınızda serbest kaldı."*
- *"Siparişinizi teslim aldınız mı?"* kutusu ve *"… bildirmezseniz sipariş onaylanmış sayılır. Bu, kusurlu ürün
  bildirme hakkınızı ortadan kaldırmaz."*
- Ürünlerde Maydanoz için *"Bulunamadı, 15,00 ₺ düşüldü"*.

2. **✓ Eksiksiz teslim aldım**.

**Görmen gereken:** *"{tarih saat}'de teslim aldığınızı onayladınız."*

3. **Bir sorun mu var?** → Hangi ürün: **Domates** · Sorun: **Ürün kusurlu / bozuk** · Ne oldu: "Domateslerin
   ikisi ezik" → **Mağazaya bildir**.

**Görmen gereken:** *"Bildiriminiz mağazaya iletildi…"* ve sipariş sayfasında *"Domates · Ürün kusurlu / bozuk —
Bildiriminiz mağazaya iletildi, inceleniyor."* Fotoğraf alanı yerine *"Fotoğraf eklemek şu anda kapalı…"*
yazması **normal** (fotoğraf deposu henüz kurulmadı).

---

## 9. Yönetici: talebe karar ver ve iade et
**Pencere:** normal (yönetici)

1. `www.bostanhane.com/yonetim/` → **SİPARİŞ → Siparişler** → sağdaki **müşteri bildirimi** süzgecinde
   **"Açık sorun bildirimi var"** → siparişin listede olduğunu gör.
2. **TALEP → Talepler** → talebe tıkla.
3. **Karar:** *Kısmen kabul et — bir kısmını iade et* · **İade edilecek tutar:** `10` ·
   **Mağazanın kararı:** "Ezik domatesler için 10 TL iade ettik." → **Kaydet**.

**Görmen gereken:** Tek bir yeşil mesaj: *"Karar kaydedildi; müşterinin kartına 10,00 ₺ iade edildi."*

4. Gizli pencerede (müşteri) sipariş sayfasını yenile.

**Görmen gereken:** *"Mağazanın kararı: Ezik domatesler için 10 TL iade ettik. 10,00 ₺ kartınıza iade edildi."*

**Gidecek bildirim:** `[DENEME] Bildiriminiz için 10,00 ₺ kartınıza iade edildi. Bostanhane`

---

## 10. Ödeme defteri
**Pencere:** normal (yönetici)

1. **ÖDEME → Ödeme işlemleri** → arama kutusuna sipariş numarası.

**Görmen gereken — üç satır, üçü de "Başarılı":**
| Tür | Tutar |
|---|---|
| Provizyon (bloke) | 571,75 ₺ |
| Çekim | 547,05 ₺ |
| İade | 10,00 ₺ |

"Bloke çözüldü" satırı **yok** — bu doğru; çekimde kalan 24,70 ₺'yi banka kendiliğinden serbest bırakır.

---

## 11. Bildirim defteri
**Pencere:** normal (yönetici)

Bütün akış boyunca müşteriye mesaj gitti — deneme modunda hiçbir yere gönderilmedi ama
defterde duruyor. Pilotta müşterinin tek bilgi kaynağı bu mesajlar olacak, o yüzden
metinleri bir kez kendi gözünle okumak önemli.

1. `www.bostanhane.com/yonetim/` → **BİLDİRİMLER → Bildirimler**.
2. Arama kutusuna sipariş numaranı yaz.

**Görmen gereken — altı satır, hepsi "Gönderildi":**

| Tür | Ne zaman gitti |
|---|---|
| Sipariş alındı | sipariş verilince |
| Gün kesildi | günü kestiğinde |
| Ürün bulunamadı | maydanoz bulunamadı denince |
| Yola çıktı | kurye yola çıkınca |
| Teslim edildi | teslim edilince |
| Talep kararı | iadeye karar verince |

**Parça sütununa bak.** Her satırda `1` yazmalı. `2 parça` yazan bir satır, o mesajın iki
SMS ücreti demek — Türkçe karakterli SMS'te sınır 70 karakter ve metin uzadıkça fatura
sessizce ikiye katlanıyor. Bir satıra tıklayınca "ölçüm" satırı kaç karakter, hangi
alfabe, kaç parça olduğunu yazıyor.

`[DENEME]` öneki 9 karakter yer kapladığı için bazı satırlar provada **2 parça**
görünebilir; bu normal, gerçek satışta önek hiç eklenmiyor.

**Kesim hatırlatması bu provada görünmez.** O mesaj kesim saatine iki saat kalınca
gidiyor; sen günü elle erken kestiğin için o pencere hiç açılmadı. Pilotta ciroya en çok
dokunacak mesaj o olacak ("18.00'de kapanıyor, eklemek istediğiniz var mı?") — gerçek bir
gün beklediğinde göreceksin.

---

## Bitti

Bütün adımlarda "Görmen gereken" ile gördüğün aynıysa sistem senin elinde de çalışıyor. Farklı bir şey
gördüysen adım numarasıyla birlikte not al; Claude Code'a "PROVA: 6. adımda şunu gördüm" diye yaz.

**Temizlik gerekmiyor.** Deneme siparişi raporlara girmez. İstersen ürün fiyatlarını bırak — gerçek
fiyatları girerken üzerine yazarsın.
