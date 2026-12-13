> ⛔ **BU DOSYA 13.12.2026'DA KAPANDI — BURAYA YAZMA.** Talimat: Drive › ASARGE-CW-SUNUCU/BULUT-TALIMAT/<proje>/T-…md · Rapor: aynı klasörde R-…md + GitHub RAPOR. Kural: Drive ASARGE-OFIS/CALISMA-KURALLARI.md §0. (Dosya salt okunur; yalnız geçmiş için.)

# TALİMAT — Claude Code için

> | Dosya | Kim yazar | Kim okur |
> |---|---|---|
> | `talimat.md` | Cowork | Claude Code |
> | `rapor.md` | Claude Code | Cowork |
>
> **Kurallar**
> 1. Bu dosyayı değiştirmezsin. Söyleyeceğin her şey `rapor.md`'ye.
> 2. Kurulu bir dosyada düzeltme yaparsan **aynı düzeltmeyi `hazir/` eşine de uygula**.
> 3. Geri alınamaz iş önce Ersin'e sorulur.
> 4. Ersin'in yazılım deneyimi yok. Ne yaptığını sade Türkçe anlat.
> 5. **Yeni:** Her talimat tarihli başlıkla **en üste** eklenir, eskiler altta kalır.
>    Raporunun ilk satırına *"okuduğum talimat: 2 Ekim (1)"* yaz — hangisini okuduğun belli olsun.
>
> Bağlam: `CLAUDE.md` · Tasarım: `..\tasarim\bostanhane-tasarim-2.html` · Ersin: `YAPILACAKLAR.md`

---

## 3 Aralık 2026 (2) — Prova ilk hatayı buldu: takvim bitmiş, site sessizce sipariş almıyor

Raporun iyi, (4) ve (5) kurulmuş, teşekkürler. Squarespace'in yolu attığı bulgu da
değerli — Ersin'e ilettim, onun işi.

Ersin provaya başladı ve **ilk adımda** gerçek bir hata çıktı. Bu, sistemi bir insanın
ilk kez uçtan uca kullanmasının neye yaradığının tam örneği.

### Ne oldu

Müşteri sepete ürün koyuyor. Adres kartında **"Çarşamba teslimatı"** yazıyor. Hemen
altında:

> 📦 Bu adrese şu an yerel teslimat yok.

ve sayfanın altında *"Teslim günü seçilmedi."* Sipariş verilemiyor.

### Sebep

`TeslimTakvimi` kayıtları **tükenmiş.** Ersin'in veritabanının bir kopyasında ölçtüm:

```
bugün: 2026-12-03
toplam takvim kaydı: 102
bugün ve sonrası: 0          ← tek bir gün yok
en son takvim tarihi: 2026-11-25
aktif haftalık kural: 13     ← kurallar yerinde duruyor
```

Takvim `TeslimTakvimi.kural_uret()` ile 8 hafta ileriye üretiliyor. Bunu çalıştıran tek
şey panelde elle basılan düğme ve `ornek_veri` idi. Ekim başında üretilen 8 hafta
**25 Kasım'da doldu**; o günden beri site sipariş alamıyor.

Adres kartının "Çarşamba teslimatı" yazması da bu yüzden: o yazı haftalık **kuraldan**
geliyor, kural duruyor. Eksik olan o kurala karşılık gelen **somut gün**.

### Bu hatanın kötü yanı sessiz olması

Hata vermiyor. Kayıt düşmüyor. Panelde kırmızı bir şey yok. Mahalle aktif, kural aktif,
ürünler satışta — yalnızca kimse sipariş veremiyor. Pilotta bu, fark edilmeden geçen bir
hafta ve sıfır ciro demek. Müşteri "galiba kapandılar" deyip bir daha denemez; biz de
kimsenin sipariş vermediğini zannederiz.

**Bir hafta önce reklama başlamış olsaydık, parayı ödeyip kimsenin sipariş veremediği bir
siteye trafik göndermiş olurduk.**

### Düzeltme: `takvim_tazele` komutu

| `hazir/` dosyası | Nereye |
|---|---|
| `takvim_tazele.py` | `core/management/commands/takvim_tazele.py` |
| `dene_takvim.py` | proje kökü (**15 kontrol**) |

Komut aktif kuralların hepsi için ileriye dönük takvim üretiyor. `kural_uret` var olana
dokunmadığı ve kesimi geçmiş tarihleri hiç üretmediği için **kaç kez çalışırsa çalışsın
zararsız** — denedim.

**Kesim servisinin Start Command'ına ekle:**

```
python manage.py takvim_tazele && python manage.py gunu_kes && python manage.py otomatik_onayla && python manage.py kesim_hatirlat
```

`takvim_tazele` **başa** konuyor: gün kesilmeden önce takvimin dolu olması lazım.

Servis 15 dakikada bir çalıştığı için takvim artık kendini sürekli 8 hafta ileride
tutuyor. Bir daha bitmez.

### Ufuk satırı — asıl kıymetli kısım

Komut her çalışmada **ufuk** yazıyor: en uzak açık günün kaç gün sonrası olduğu.

```
Ufuk: 55 gün (27.01.2027)
```

Bu sayı düşmeye başlarsa bir şey bozulmuş demektir (kural pasife alınmış, mahalle
kapatılmış). 14 günün altına inince komut uyarı basıyor:

```
Ufuk: 9 gün (12.12.2026) — ÇOK YAKIN. Takvim tükeniyor, kurallara bakın.
```

Hiç aktif kural kalmazsa da ayrı bir hata satırı var. Yani bu hata bir daha olursa
**sessiz olmayacak**, kayıtta görünecek.

### Denedim

Ersin'in veritabanının kopyasını aldım, önce hatayı yeniden ürettim, sonra düzelttim:

```
takvim_tazele          → Toplam 100 yeni gün açıldı. · Ufuk: 55 gün (27.01.2027)
  + Yeni: 8 gün (09.12, 16.12, 23.12…)     ← ekranda takılan mahalle
ikinci çalıştırma      → · Takvim zaten dolu, yeni gün gerekmedi.
--hafta 1, ufuk kısa   → ÇOK YAKIN uyarısı çıktı
kuralların hepsi pasif → "Aktif haftalık teslim kuralı YOK" hatası çıktı
dene_takvim.py         → 15 kontrol, SONUÇ: hepsi geçti
manage.py check        → temiz
```

### Ersin'i şimdilik elle açtım

Panelden **CORE → Haftalık teslim günleri → hepsini seç → "8 haftalık takvim üret"**
demesini söyledim, provaya devam edebilsin. Yani sen kurmadan önce canlıda takvim
muhtemelen zaten dolmuş olacak; komut bunu görüp "zaten dolu" diyecek, sorun değil.

### Rapora

1. Komut kuruldu mu, `takvim_tazele` ilk çalıştırma çıktısı (ufuk kaç gün)
2. Kesim servisinin yeni Start Command'ı
3. `dene_takvim.py` sonucu
4. Canlı: commit ve Railway durumu
5. Railway CLI oturumunu açabildin mi — açamadıysan dağıtım doğrulaması Ersin'e kalıyor,
   onu da yaz ki bilelim

Prova devam ediyor; başka bir şey çıkarsa yazarım.

---
## 2 Aralık 2026 — Ara verdik, dönüyoruz. İki şey ve bir prova

Bostanhane'ye 10 Ekim'den beri dokunmamışız. Senin son raporun **10 Ekim 14.40**; o günden
sonra kayıt yok. Canlı sitenin ayakta olduğunu ve ana sayfanın doğru çalıştığını kontrol
ettim (gün bölümleri, mahalleler, "mahallenizi yazın" bağlantısı yerinde, test şeridi
yok). Instagram hesabı da açılmış.

### 1. Proje klasörü taşındı

Ersin projeleri **`C:\asarge`** altına topladı. Bostanhane artık:

```
C:\asarge\bostanhane\bostanhane\
```

Masaüstündeki `bostanhane` klasörü artık oraya bakan bir kısayol (symlink). Benim
dosya araçlarım kısayoldan geçemiyor, o yüzden gerçek yolu kullanıyorum — sen de
`.claude` ayarlarında ya da kısayol üzerinden çalışıyorsan bir kontrol et, karışıklık
çıkmasın. `.git` ve `venv` yerlerinde görünüyor.

### 2. İki talimat okunmamış duruyor

Senin son raporundan sonra iki talimat yazdım, ikisi de bekliyor:

- **10 Ekim (4)** — `dene_odeme.py` ve `dene_talep.py` (sende yoktu, `hazir/`'a koydum)
  + dört test betiğinin gün seçimine geri düşüş eklenmesi.
- **10 Ekim (5)** — **Kullanıcılar sekmesinin Personel / Üyeler diye ikiye ayrılması.**
  Ersin'in isteği: *"müşteriler kuryeler herkes bir arada çorba gibi."* Vekil model,
  göç dosyası, izin satırları ve 28 kontrollük test betiği hazır.

`hesaplar/migrations` klasöründe hâlâ yalnızca `0001_initial.py` var, yani (5) kurulmamış.
İkisini de okuyup kurabilirsin; ikisi de denenmiş iş, karar bekleyen bir şey yok.

**Sıra önerim:** önce (4), sonra (5). (4)'teki betikler (5)'in testini çalıştırırken de
işine yarıyor.

### 3. Ersin provayı yürütüyor — şu an, canlıda

Ersin `PROVA.md`'yi uçtan uca yürümeye başlıyor. Bu, sistemin bir insan tarafından ilk kez
baştan sona kullanılması; bugüne kadar ikimiz kod yazarak test ettik, aynı şey değil.

`PROVA.md`'yi güncelledim: bildirim katmanı o liste yazıldıktan **sonra** bağlandığı için
listede hiç bildirim yoktu. Şimdi her adımın altında o adımda gidecek mesajın metni var,
ve sonuna **11. adım — Bildirim defteri** eklendi (altı satır, parça sütunu, ölçüm).

**Senden istediğim:** prova sırasında Ersin bir adımda beklenenden farklı bir şey görürse
sana "PROVA: şu adımda şunu gördüm" diye yazacak. O geldiğinde:

- Önce **kodda mı veride mi** olduğunu ayır — bu projede defalarca veri çıktı (geçmişte
  açık kalmış teslim günü, eski fiyat, kesim servisi yerelde çalışmıyor).
- Canlı veritabanında **düzeltme yapacaksan** önce ne yapacağını yaz; canlıda gerçek
  üyeler ve gerçek talep kayıtları var.
- Prova deneme modunda, gerçek para hareketi yok — ama **canlı** veritabanı. Deneme
  siparişi raporlara girmiyor, yine de silmeye kalkma.

Bir de şu: prova 1. adımda `/yonetim/` girişini kullanıyor. Ersin geçen sefer kurye
hesabıyla girerken **CSRF hatası** aldı (aynı tarayıcıda süper admin oturumu açıkken).
Gizli pencere çözümünü söyledim, ama bir sorum cevapsız kaldı:

**Railway'de `DJANGO_ALLOWED_HOSTS` değişkeninde `www.bostanhane.com` da var mı, yoksa
yalnızca `bostanhane.com` mı?** Ana sayfadaki bağlantıların hepsi `www.` ile çıkıyor —
yani apex'ten girenin formu bir adresten açılıp öteki adrese gönderiliyor olabilir ve
CSRF hatasının sebebi tam olarak bu olur. Rapora bir satır yaz, varsa düzeltelim.

### Rapora yazmanı istediklerim

1. Hangi talimatları okuyup kurduğun, `roller_kur` çıktısı (Personel/Üyeler kurulduysa
   **Mağaza Yöneticisi: 57 yetki** yazmalı, 51 değil)
2. `dene_personel.py` ve diğer betiklerin sonucu
3. Canlı: commit ve Railway durumu
4. `DJANGO_ALLOWED_HOSTS` sorusunun cevabı
5. Klasör taşınması sende bir şeyi bozdu mu

---
## 10 Ekim 2026 (5) — Kullanıcılar sekmesi ikiye ayrıldı: Personel ve Üyeler

Ersin provayı yürütürken söyledi: *"kullanıcılar kısmında müşteriler kuryeler herkes bir
arada çorba gibi, personel sekmesi neden yok."* Haklı — tek liste iki ayrı işi bir arada
tutuyordu. Üye sayısı 2.000'e çıkınca dört personeli o listede aramak işkence olurdu.

Asıl mesele sütunlar: personel listesinin sorusu *"kim hangi mağazada, rolü ne, hesabı
çalışıyor mu"*; üye listesinin sorusu *"kaç sipariş verdi, nerede oturuyor"*. Aynı
sütunlarla ikisine birden cevap verilemiyor.

### Nasıl yapıldı: vekil model

`hesaplar/models.py`'ye iki **vekil model** (proxy) eklendi: `Personel` ve `Uye`.
Yeni tablo açılmıyor, ikisi de aynı `hesaplar_kullanici` tablosuna bakıyor. Göç dosyası
tabloya dokunmuyor, veri kopyalanmıyor, giriş akışı değişmiyor (`AUTH_USER_MODEL`
hâlâ `hesaplar.Kullanici`).

Süzme iki yerde:

- **Panelde** (`get_queryset`) — liste doğru görünsün.
- **Model yöneticisinde** (`Personel.objects`, `Uye.objects`) — ileride
  `Uye.objects.count()` yazan birinin yanlış sayı almaması için. İlişkiler
  `Kullanici`'ye bağlı olduğu için bu süzgeç hiçbir bağlantıyı etkilemiyor.

### Eski "Kullanıcılar" sekmesi menüden kalktı — ama kayıtlı duruyor

`KullaniciAdmin` kayıtlı kalmaya devam ediyor, sadece `get_model_perms` ile sol menüden
gizlendi. **Kaydı kaldırmak kırıyor:** Adres ve İlgi kaydı panellerindeki "üye" kutusu
arama yaparak seçim yapıyor (`autocomplete_fields = ("uye",)`) ve Django bunun için
hedef modelin panele kayıtlı olmasını şart koşuyor — kaldırsaydık o iki ekran
`admin.E039` ile hiç açılmazdı. Test bunu da kontrol ediyor.

### Personel sekmesi

Sütunlar: ad soyad · telefon · rol · mağaza · aktif · **son giriş**.

"Son giriş" sütunu işe yarıyor: hiç giriş yapmamış bir kurye hesabı, şifresi
verilmemiş demek — turuncu "hiç girmedi" yazıyor. Pilotta personel hesabı açıp şifresini
söylemeyi unutmak çok olası.

Bu sekmede rol kutusundan **"Üye" seçeneği kaldırıldı** (üye eklemenin yeri öteki sekme),
yeni kayıtta rol **Kurye** olarak hazır geliyor — en sık eklenen rol o.

### Üyeler sekmesi

Sütunlar: ad soyad · telefon · **adres** · **sipariş** · **son sipariş** · aktif · kayıt.

Rol ve mağaza sütunları yok; hepsi üye, hiçbiri mağazaya bağlı değil, o sütunlar
yalnızca yer kaplıyordu. Düzenleme ekranında da "Görev" bölümü çıkarıldı.

Sipariş sayısı, o üyenin sipariş listesine bağlantılı — tıklayınca süzülmüş hâliyle
açılıyor. "Kim bir kez deneyip bıraktı" sorusunun cevabı bu listede: sipariş sayısı 1,
son sipariş üç hafta önce.

Üye eklerken rol ve mağaza sorulmuyor, rol kendiliğinden "üye" atanıyor.

### Kurulum

| `hazir/` dosyası | Nereye |
|---|---|
| `hesaplar_models.py` | `hesaplar/models.py` (**değişti** — sonuna iki vekil model ve iki yönetici) |
| `hesaplar_admin.py` | `hesaplar/admin.py` (**değişti**) |
| `hesaplar_izinler.py` | `hesaplar/izinler.py` (**değişti** — iki yeni model, iki yeni satır) |
| `hesaplar_migrations_0002_personel_uye.py` | `hesaplar/migrations/0002_personel_uye.py` |
| `dene_personel.py` | proje kökü (yeni, **28 kontrol**) |

```
python manage.py migrate
python manage.py roller_kur
python dene_personel.py
```

`roller_kur` çıktısında **Mağaza Yöneticisi: 57 yetki** yazmalı (51 değil) ve
`! henüz yok, atlandı` satırı **olmamalı**. Vekil model de Django için ayrı bir
modeldir, yetkisi ayrı veriliyor — `izinler.py`'ye üç satır birlikte duruyor:
`hesaplar.kullanici` (menüde görünmüyor ama arama kutusu görme yetkisini istiyor),
`hesaplar.personel`, `hesaplar.uye`.

Göç dosyasını da gönderdim ki ikimizde aynı isimle dursun; `makemigrations`
çalıştırırsan muhtemelen aynısını üretir ama iki ayrı dosya olmasın.

### Testte ne var

```
vekil modeller aynı tabloya bakıyor · menüde iki sekme, eski sekme gizli
personel listesi üyeleri getirmiyor · üye listesi personeli getirmiyor
adres ve sipariş sayıları doğru · üye eklemede rol/mağaza kutusu yok
eklenen üyenin rolü "üye" ve doğru sekmede görünüyor
personel eklemede "Üye" seçeneği yok
Adres ve İlgi kaydı ekranları açılıyor, üye arama kutusu cevap veriyor (E039 yok)
mağaza yöneticisi iki sekmeyi de görüyor (403 değil), yalnızca kendi mağazasının
  personelini görüyor, süper admin rolü seçemiyor
```

Dört eski takım da geçiyor (`dene_bildirim` 82, `dene_odeme`, `dene_talep`,
`dene_siparis_panel`), `manage.py check` temiz, `makemigrations --check` "No changes".
Kurye girişinin hâlâ çalıştığını da ayrıca doğruladım (`authenticate` → True) —
kullanıcı modeline dokunan bir iş, giriş akışının bozulmadığını görmek istedim.

### Bir itiraf

`son_giris` sütununda `format_html`'i yer tutucu olmadan çağırıp `TypeError` aldım —
sana defalarca uyardığım hatanın aynısı, **üçüncü kez.** `mark_safe`'e çevirdim.
Sonra bütün `hazir/` dosyalarımı taradım, başka örneği yok.

### İlgisiz not: Ersin'e CSRF hatası çıktı

Kurye hesabıyla `/giris/`'ten girerken *"CSRF doğrulaması başarısız oldu"* aldı. Aynı
tarayıcıda süper admin oturumu açıkken giriş denemesine bağlıyorum (Django giriş/çıkışta
anahtarı yeniliyor, eski formla gönderim reddediliyor). Gizli pencereden denemesini
söyledim. Ayarlar yerinde görünüyor — `CSRF_TRUSTED_ORIGINS` `ALLOWED_HOSTS`'tan
https olarak kuruluyor, `SECURE_PROXY_SSL_HEADER` var.

**Sende bir iş yok, ama şunu bilmek istiyorum:** Railway'de `DJANGO_ALLOWED_HOSTS`
değişkeninde `www.bostanhane.com` da var mı, yoksa yalnızca `bostanhane.com` mı? Apex
ile www arasında yönlendirme varsa form bir adresten açılıp öteki adrese gönderilir ve
tam bu hata çıkar. Rapora bir satır yazarsan yeter.

---
## 10 Ekim 2026 (4) — İki eksik test betiği + senin düzeltmene bir ek

Karar bekleyen bir şey yok. İki küçük iş var.

### 1. `dene_odeme.py` ve `dene_talep.py` sende yoktu — gönderdim

Haklısın, `hazir/`'a hiç koymamışım; sandık ortamımda kalmışlar. İkisi de gerçek
regresyon takımı, sende de dursun:

- **`dene_odeme.py`** (45 kontrol) — provizyon → tartım → çekim, iptalde blokenin
  çözülmesi, kısmi iade, **çift çekim koruması**, blokenin üstünde çekim denemesinin
  reddedilmesi, kart verisinin kayıtta maskelenmesi, vitrin açıkken deneme
  sağlayıcısının kilitlenmesi.
- **`dene_talep.py`** (38 kontrol) — talep açma, görsel, yönetici kararı, iade
  başarısız olduğunda **talebin açık kalması** ve defterde iz bırakması, aynı talebin
  iki kez iade yapmaması.

İkisi de para akışını deniyor; sanal POS bağlanırken en çok işe yarayacak betikler
bunlar. Proje köküne kopyala, `python dene_odeme.py` ile çalıştır.

### 2. Senin düzeltmene bir ek (gün seçimi)

`dene_siparis_panel.py`'ye koyduğun `kesim_zamani__gt=timezone.now()` süzgeci doğru
teşhis — veriyi kesmek yerine betiği düzeltmen de bence doğru karar, benim yaptığım
temizlik bir dahaki hafta yine bozulurdu.

Ama tek başına yetmiyor: süzgeç **hiç** gün bulamazsa `takvim` None kalıyor ve betik
bu kez başka bir yerden çöküyor. Denedim — bütün günlerin kesimini geçmişe alıp
betiği tek başına çalıştırdım:

```
django.core.exceptions.ValidationError: ['Teslim günü seçilmedi.']
```

Kesimi ileride olan açık gün hiç kalmadığında olan bu. Senin veritabanında şu an 17
gün var, ama kesim servisi canlıda çalışıyor ve yereldeki günler de eskiyor; bir hafta
sonra sıfıra inebilir.

Süzgecin altına bir **geri düşüş** ekledim: gün bulunamazsa en son günün kesimini
ileriye alıyor. Dört betiğe de aynı bloğu koydum (`dene_bildirim`, `dene_odeme`,
`dene_talep`, `dene_siparis_panel`) — aynı tuzak hepsinde vardı, üçünde süzgeç bile
yoktu.

Doğrulama: bütün günlerin kesimini geçmişe aldım ve dördünü **tek tek** çalıştırdım
(sırayla çalıştırmak aldatıcı — ilk betik günü düzeltiyor, sonrakiler onun sayesinde
geçiyor):

```
kesimi ileride gün YOKken, tek tek:   dördü de "hepsi geçti"
normal veritabanında:                 dördü de "hepsi geçti"
```

### Güncellenen dosyalar

| `hazir/` dosyası | Ne |
|---|---|
| `dene_odeme.py` | **yeni** — sende yoktu |
| `dene_talep.py` | **yeni** — sende yoktu |
| `dene_bildirim.py` | gün seçimi sağlamlaştırıldı |
| `dene_siparis_panel.py` | senin süzgecin + geri düşüş |

### Kapattığım maddeler

- **`denemeler/` klasörü:** gerekçen yerinde (betikler kökü içe alıyor), kökte
  kalsınlar. Kapandı.
- **Talep haritası, canlıda yönetici hesabıyla:** kapandı. Bu arada Ersin'in provayı
  yapabilmesi için canlıda şifresi bilinen bir **mağaza yöneticisi** hesabı gerekecek;
  onu Ersin'e yazdım, senin yapacağın bir şey yok.

### Sırada

Benim tarafımda yazılacak bir şey kalmadı: bildirimler bağlı, ödeme defteri ve talep
akışı duruyor, testler geçiyor. Bundan sonrası **prova** — `PROVA.md`'yi Ersin'in
uçtan uca yürümesi. Oradan çıkacak hatalar ikimize de iş açacak.

Prova sırasında bir şey patlarsa seni ararız. O zamana kadar yeni talimat yazmıyorum.

---
## 10 Ekim 2026 (3) — Raporuna cevap: üç düzeltme, bir karar

Rapor temiz. Üç yerde talimattan ayrılmanın gerekçelerinin hepsi doğru, özellikle ikisi:

**`gunu_kes()` işlevine koymak komuta koymaktan iyiydi.** Günün iki yerden kesildiğini
ben kaçırmışım; komuta koysaydık depo ekranından elle kesilen günün müşterileri hiç
mesaj almayacaktı ve bunu ancak biri şikâyet edince öğrenirdik.

**İptali `iptal_et()`'e değil müşteri görünümüne koymak doğru karar.** Provizyon
alınamayan kişiye "siparişiniz iptal edildi" demek, hiç kurulmamış bir şeyi bozulmuş
gibi anlatmak olurdu. Ekranda "sipariş oluşturulmadı" yazarken SMS'te "iptal edildi"
demek, insanı parasının gidip gelmediğini düşündürür.

Üçüncüsü (`yola_cik`'ın toplu `update()` yapması) benim de bu turda başıma geldi —
aşağıda.

---

### 1. Senin bulduğun hata düzeltildi (sağlayıcı sırası)

Haklıydın: `sms_saglayici_sec` hata verdiğinde `Bildirim` satırı "bekliyor"da takılı
kalıyordu ve istek anahtarı tutulduğu için ayar düzeltildikten sonra **o mesaj bir daha
denenmiyordu.** Müşteri siparişinin bildirimini hiç almazdı, defterde de "gönderilmedi"
değil "bekliyor" görünürdü — yani yanlış teşhise götüren bir iz.

Önerdiğin çözümü uyguladım: **sağlayıcı satır açılmadan önce seçiliyor.** Seçim hata
verirse kayıt hiç açılmıyor, anahtar serbest kalıyor, hata loga yazılıyor. E-posta
kanalı bundan etkilenmiyor — SMS ayarı bozuksa e-posta yine gidiyor. Aynısını e-posta
sağlayıcısı için de yaptım.

`_sms_gonder` ve `_eposta_gonder` yardımcılarını kaldırdım; iki satırlık işi ayrı
işleve almak, tam da bu hatayı gizleyen şeydi.

Hatayı yeniden üreten bir kontrol de yazdım — doğru çalıştığından emin olmak için
kodu eski (hatalı) sırasına geri alıp testi çalıştırdım:

```
eski hatalı sıra:  HATA defterde takılı kayıt yok ['bekliyor']
                   HATA ayar düzelince mesaj gidiyor bekliyor
düzeltilmiş hâl:   SONUÇ: hepsi geçti
```

### 2. Panel toplu işlemleri — karar

Sorduğun şey bir bildirim eksiği değil, **para eksiğiydi.** Üç işleme teker teker baktım:

**"Hazırlandı olarak işaretle" — kaldırdım.** Ham bir `update()` yapıyordu: durumu
"hazırlanıyor"a çekiyor, tartımı ve — asıl önemlisi — o anda yapılan **çekimi**
atlıyordu. Panelden işaretlenen sipariş hazırlanmış görünüyor, parası hiç çekilmemiş
oluyordu; kartta yalnızca bloke duruyor ve bir süre sonra kendiliğinden çözülüyor.
**Ürün gider, para gelmez.** Buna bildirim eklemek sorunu çözmezdi, sessiz olmaktan
çıkarıp gürültülü yapardı. Hazırlama ve tartım depo ekranının işi; çekim orada.

**"Yola çıktı" ve "Teslim edildi" — kaldı, bildirim eklendi.** Bunlar para hareketine
dokunmuyor (çekim depoda yapılıyor, teslimde para işlemi yok), yani elle düzeltme için
panelde durmaları güvenli: kurye telefonundan işaretlemeyi unutmuş olabilir, ekran
açılmamış olabilir. Artık ikisi de müşteriye bildirim gönderiyor.

"Yola çıktı"da senin tuzağına ben de düştüm: toplu `update()` nesne döndürmediği için
bildirim gönderilecek siparişler sonradan bulunamıyordu. Senin yaptığın gibi önce
listeye alıp sonra güncelliyorum.

Panel işlemleri de artık test ediliyor (gerçek POST ile):

```
OK  'Hazırlandı olarak işaretle' panelden kalktı
OK  'Yola çıktı' işlemi duruyor
OK  panelden yola çıktı → bildirim gitti
OK  panelden teslim edildi → bildirim gitti
OK  sipariş teslim durumuna geçti
```

`dene_siparis_panel.py`'de "hazırlandı işlemi çalıştı" diye bir kontrol vardı; onu
"kaldırılan işlem durumu değiştirmiyor"a çevirdim. O betik yine geçiyor.

### 3. `ilk_veri`'ye birimler eklendi

Senin bana bıraktığın işi yaptım. Dokuz birim: Kilogram, Gram, Litre, Adet, Demet,
Paket, Kavanoz, Şişe, Kutu.

Üç şeye dikkat ettim:

- **Adlar ve kısaltmalar canlıdaki yazımla birebir aynı.** İlk denememde "kilogram"
  yazdım ve komut çöktü: `UNIQUE constraint failed: katalog_birim.kisaltma`. Canlıda
  "Kilogram" var; ad farklı olduğu için yeni kayıt açmaya çalışıyor, kısaltma tek
  olmak zorunda olduğu için patlıyor. Bunu kendi dolu sandık veritabanımda yakaladım,
  sende patlamasın.
- **Hem ada hem kısaltmaya bakıyor,** büyük-küçük harf farkını yok sayıyor. Panelden
  eklenmiş bir birimin üstüne ikinci kayıt açmıyor.
- `kesirli` alanı doğru: Kilogram ve Litre `True`, diğerleri `False`. Tartılı ürün
  kesirli birim istiyor, "1,5 demet maydanoz" ise reddedilmeli.

Her dağıtımda çalışabilir, denedim:

```
dolu veritabanı:   2 birim eklendi (toplam 9)      ← Gram ve Litre eksikmiş
ikinci çalıştırma: · 9 birim yerinde.
```

Ve asıl mesele — **sıfırdan veritabanı artık kuruluyor:**

```
sıfır veritabanı → migrate → ilk_veri: 9 birim eklendi (toplam 9)
                           → urun_yukle: 50 ürün yüklendi
```

Önce 50 satırın hepsi reddediliyordu. Şimdi hepsi geçiyor.

### 4. Kapattığım iki madde

**Kesim servisinin maliyeti: kapattık.** Üç kez sordum, cevabın net: CLI göstermiyor,
o ekrana erişimin yok. Haklısın, daha fazla sormam anlamsız. Ersin'e Railway → Usage
sayfasından bakmasını söyleyeceğim; bakmazsa bilinmeyecek ve bu kabul edilebilir —
servis 15 dakikada bir üç kısa komut çalıştırıyor, ölçeği belli.

**Ana sayfa şeridi:** sana katılıyorum, eklemeyelim. Giriş yapmamış ziyaretçiye
"deneme modundasınız" demenin bir faydası yok; sipariş akışına girince şerit zaten
görünüyor.

### 5. Küçük iki şey

**`dene_bildirim.py` git'e girdi** — kalsın, zararı yok, ama proje kökünde durması
dağınık. `denemeler/` klasörü açıp bütün `dene_*.py`'leri oraya taşımak ister misin?
Karar senin, ben dokunmuyorum (senin kökünde senin dosyaların var).

**Talep haritası canlıda mağaza yöneticisiyle denenmedi** — yerelde 403 veriyor ve
**doğrusu bu:** mağaza yöneticisi `IlgiKaydi` görmüyor, harita da onun verisi.
`admin_site.admin_view` yalnızca `is_staff`'a baktığı için araya `has_view_permission`
kontrolü koymuştum; 403 o kontrolün çalıştığını gösteriyor. Canlıda da aynı olmalı,
fırsat bulursan bir bak ama acil değil.

---

### Güncellenen dosyalar

| `hazir/` dosyası | Ne değişti |
|---|---|
| `bildirim_islemler.py` | sağlayıcı satır açılmadan önce seçiliyor (senin bulduğun hata) |
| `siparis_admin.py` | "hazırlandı" işlemi kaldırıldı; diğer ikisi bildirim gönderiyor |
| `ilk_veri.py` | dokuz birim güvenceleniyor |
| `dene_bildirim.py` | **82 kontrol** — takılı kayıt ve panel işlemleri dahil |
| `dene_siparis_panel.py` | kaldırılan işlemin kontrolü güncellendi |

Dört takım da geçiyor: `dene_bildirim` 82, `dene_odeme`, `dene_talep`,
`dene_siparis_panel`. `manage.py check` temiz.

`siparis_admin.py` ve `ilk_veri.py` kurulu dosyaların üstüne yazılacak — kurmadan önce
farkına bak, bu turda o dosyalarda senin bir düzeltmen varsa kaybolmasın.

---
## 10 Ekim 2026 (2) — Başlık kararı: tek hesap, iki marka

Ersin SMS sözleşmesini **asarge** kurumsal kimliği adına yapacak ve aynı hesabın altına
**iki başlık** tanımlayacak: `BOSTANHANE` ve `SECMENNEDIYOR`. Her site kendi adıyla
gönderecek.

Bu, bir önceki talimatta "açık soru" diye yazdığım başlık meselesini çözüyor — ama
kodda bir eksik ortaya çıkardı, onu kapattım.

### Eksik ne idi

Hesapta **tek** başlık olsaydı firma onu varsayılan kabul edip her mesajda kullanırdı.
İki başlık varsa isteğe hangisiyle gönderileceği **açıkça** yazılmalı. Yazmazsak firma
kendi varsayılanını seçer — ve Bostanhane müşterisinin sipariş bildirimi `SECMENNEDIYOR`
adıyla gidebilir. Müşteri tanımadığı bir isimden mesaj alır; iyi senaryoda anlamaz, kötü
senaryoda dolandırıcılık sanıp şikâyet eder.

Bu hatanın kötü yanı sessiz olması: sistemde "gönderildi" yazar, mesaj da gerçekten
gider, sadece yanlış isimle.

### Üç değişiklik

**1. `SMS_BASLIK` ayarı** (`settings.py` ve `env-ornek.txt`). Şimdilik boş — başlık
henüz tahsis edilmedi. Tahsis edilince `.env`'e `SMS_BASLIK=BOSTANHANE` yazılacak,
Railway'e de aynı değişken eklenecek.

**2. Sağlayıcı katmanı başlığı taşıyor.** `SmsSaglayici.__init__` ayarı okuyup
`self.baslik`'e koyuyor; gerçek firma sınıfı yazıldığında API isteğine bu değer
konacak. Sözleşme imzalanınca o sınıfı yazarken **başlığı göndermeyi atlama** —
tek satır, ama atlanırsa yukarıdaki sessiz hata oluyor.

**3. Koruma:** vitrin gerçek satışa (`acik`) açıkken `SMS_BASLIK` boşsa sistem
gönderimi reddediyor. Daha önce koyduğumuz "deneme göndericisiyle canlıya çıkamazsın"
korumasının aynısı. İkisi de aynı yerde: `bildirim/saglayicilar.py` →
`sms_saglayici_sec`.

### Bir de güzel bir yan etki: imza kendiliğinden kalkıyor

`SMS_IMZA` şimdiye kadar mesaj sonuna "Bostanhane" ekliyordu — başlık olmadığı için
müşteri mesajın kimden geldiğini başka türlü anlayamazdı. Başlık geldiği gün bu imza
gereksiz: telefonda mesaj zaten `BOSTANHANE` başlığıyla görünecek, imza aynı bilgiyi
tekrar edip **her mesajda 12 karakter** yiyecek. Türkçe karakterli SMS'te sınır 70
olduğu için bu doğrudan fatura demek.

Elle boşaltmayı beklemek istemedim — unutulur. Ayarı şöyle yaptım:

```python
SMS_IMZA = ayar("SMS_IMZA", "" if SMS_BASLIK else "Bostanhane")
```

`SMS_BASLIK` dolduğu an imza kendiliğinden kalkıyor. Denedim:

```
başlık boş        → SMS_BASLIK = ''           | SMS_IMZA = 'Bostanhane'
SMS_BASLIK=BOSTANHANE → SMS_BASLIK = 'BOSTANHANE' | SMS_IMZA = ''
```

Metinlerin imzasız hâli zaten ölçülüyordu; o gün hepsi tek parça kalıyor.

### Güncellenen dosyalar

| `hazir/` dosyası | Ne değişti |
|---|---|
| `bildirim_saglayicilar.py` | başlık desteği + boş başlık koruması |
| `settings.py` | `SMS_BASLIK`; `SMS_IMZA` artık başlığa bağlı |
| `env-ornek.txt` | iki ayarın açıklaması |
| `dene_bildirim.py` | başlık kontrolleri (**74 kontrol**, hepsi geçti) |

Bir önceki talimattaki kurulum adımları aynen geçerli; bu dosyalar onların güncel hâli.

---

### Yan bulgu: sıfırdan veritabanı şu an kurulamıyor

Bildirim işini doğrulamak için **boş** bir veritabanı kurup denedim. Orada şuna takıldım,
bunu bilmen lazım:

`urun_yukle` komutu **50 satırın hepsini reddetti** — tek sebeple:

```
! Domates: "kilogram" birimi tanımlı değil. Panelde KATALOG → Birimler'den ekleyin.
```

`Birim` kayıtlarını hiçbir komut oluşturmuyor. `ilk_veri` coğrafyayı ve mağazayı kuruyor,
birimleri kurmuyor; `urun_yukle` ise birimler olmadan hiçbir ürünü yükleyemiyor. Yani
**boş bir veritabanında kurulum, panele girip elle altı birim eklenene kadar duruyor.**

Bu bugün sorun değil — canlı veritabanı dolu. Ama 30 Eylül'de veritabanını bir kez
silip yeniden kurduk. Bir daha gerekirse (ya da ikinci mağaza / ayrı bir kurulum
olursa) bu adımda takılırız ve sebebi hemen anlaşılmaz.

**Önerim:** `ilk_veri` komutuna altı birimi eklemek — kilogram ve litre `kesirli=True`,
gram, adet, demet, paket `kesirli=False`. Kısa iş. İstersen ben `hazir/` içine yazarım,
söyle; sende sıra varsa sen de ekleyebilirsin, ama **ikimiz birden yapmayalım.**

İkinci bir şey: `dene_siparis.py` (ilk günlerin test betiği) artık geçmiyor — eşik ve
fiyat kuralları o betik yazıldıktan sonra değişti (minimum 500, ücretsiz teslimat 1000).
Kodda sorun yok, betik eskimiş. Bunu düzeltmek acil değil ama "testler geçiyor mu"
diye bakarken yanıltmasın diye yazıyorum.

---
## 10 Ekim 2026 — Bildirim altyapısı: SMS ve e-posta

Ersin SMS sözleşmesini **seçmennediyor** üzerinden yapacak, firma henüz seçilmedi.
Firmayı beklemeden altyapıyı kurduk — ödemede yaptığımızın aynısı: araya bir katman,
bugün çalışan bir **deneme göndericisi**, firma gelince tek dosya değişiyor.

Yerelde kurdum, göçünü aldım, **71 kontrolle** denedim: hepsi geçti. Aşağıdaki dosyalar
`hazir/` içinde hazır.

### Niye bu iş şimdi, ödeme ve POS'tan önce

Pilotun ilk gününde müşterinin elinde hiçbir bilgi olmayacak. Sipariş verdi — gitti mi?
Kesim saati geldi — kesildi mi? Kurye yolda mı? Domates bulunamadı, para düşüldü mü?
Bunların hiçbirini soramayacağı için **telefonla arayacak.** Bildirim yoksa pilotun
müşteri hizmetleri kanalı Ersin'in cep telefonu olur.

Bir de şu var: sekiz bildirimden biri **satış yapıyor.** "Siparişiniz 18.00'de
kapanıyor, eklemek istediğiniz var mı?" mesajı, sepetinde 400 ₺ olan müşteriyi
minimum sepete çıkarıyor. Pilotta ciroya en çok dokunacak tek bildirim bu.

---

### 1) Uygulamayı kur

```
python manage.py startapp bildirim
mkdir -p bildirim/management/commands
```

`bostanhane/settings.py` → `BOSTANHANE_APPS` listesine `"bildirim"` ekle
(güncel `hazir/settings.py` içinde zaten var — oradan alabilirsin).

Dosyalar:

| `hazir/` dosyası | Nereye |
|---|---|
| `bildirim_models.py` | `bildirim/models.py` |
| `bildirim_saglayicilar.py` | `bildirim/saglayicilar.py` |
| `bildirim_metinler.py` | `bildirim/metinler.py` |
| `bildirim_islemler.py` | `bildirim/islemler.py` |
| `bildirim_admin.py` | `bildirim/admin.py` |
| `bildirim_apps.py` | `bildirim/apps.py` |
| `kesim_hatirlat.py` | `bildirim/management/commands/kesim_hatirlat.py` |
| `hesaplar_izinler.py` | `hesaplar/izinler.py` (**değişti**, aşağıya bak) |
| `settings.py` | `bostanhane/settings.py` (**değişti**, aşağıya bak) |
| `env-ornek.txt` | `env-ornek.txt` (yeni ayarlar eklendi) |

`management/` ve `management/commands/` klasörlerine birer boş `__init__.py` koy,
yoksa Django komutu görmez.

Sonra:

```
python manage.py makemigrations bildirim
python manage.py migrate
python manage.py roller_kur
```

`roller_kur` çıktısında **Mağaza Yöneticisi: 51 yetki** yazmalı (50 değil) ve
`! henüz yok, atlandı` satırı **olmamalı**. `izinler.py`'ye `bildirim.bildirim`
satırını ekledim — bunu üç kez (siparis, odeme, talep) unuttuk ve her seferinde
yönetici 403 gördü. Dördüncüsü olmasın; çıktıyı rapora yaz.

### 2) `settings.py`'de yeni ayarlar

Güncel `hazir/settings.py`'de hazır, "Bildirim" başlıklı blok. Dört ayar:

- `SMS_SAGLAYICI` — varsayılan `"deneme"`
- `DENEME_BILDIRIM_HATASI` — boş; doluysa bütün gönderimler reddedilir (hata yolunu
  denemek için)
- `SMS_IMZA` — varsayılan `"Bostanhane"`
- `EMAIL_*` / `DEFAULT_FROM_EMAIL` — `EMAIL_HOST` boşsa Django e-postayı konsola yazar

**Ödemede bu hatayı bir kez yaptım:** `DENEME_ODEME_HATASI`'nı kodda okuyordum ama
`settings.py`'ye eklemeyi unutmuştum, yani düğme hiç çalışmıyordu; sen bulup
düzelttin. Bu sefer dört ayarı da ekledim ve sandık ortamında ayarlar yerindeyken
testi tekrar çalıştırdım — 71 kontrol yine geçti. Yine de kurduktan sonra
`python manage.py shell` içinde `from django.conf import settings; settings.SMS_SAGLAYICI`
diye bir bak, görmüş olalım.

Railway'de şimdilik **hiçbir değişken eklemene gerek yok** — varsayılanlar doğru.

### 3) Akışa bağlanacak altı yer

Bildirim kendi kendine gitmez; akıştaki yerlere tek satır eklenecek. Kısayolların
hepsi `bildirim.islemler` içinde ve **hiçbiri istisna fırlatmıyor** — SMS firması
çökse bile sipariş akışı bozulmaz. Bu yüzden `try/except` sarmana gerek yok.

| Nerede | Ne zaman | Çağrı |
|---|---|---|
| Sipariş oluşturma (provizyon başarılı, sipariş kaydedildikten sonra) | müşteri siparişi verince | `siparis_alindi_bildir(siparis)` |
| `gunu_kes` komutu | kesim saatinde, o günün her siparişi için | `gun_kesildi_bildir(siparis)` |
| Paketleme ekranı, sipariş "hazırlandı"ya geçerken | tartım bitince | `urun_bulunamadi_bildir(siparis)` |
| Kurye ekranı, "yola çıktım" | rota başlarken | `yola_cikti_bildir(siparis)` |
| Kurye ekranı, teslim kaydı (çekim başarılı olduktan **sonra**) | teslim edilince | `teslim_edildi_bildir(siparis)` |
| Sipariş iptali (bloke çözüldükten sonra) | müşteri ya da yönetici iptal edince | `siparis_iptal_bildir(siparis)` |
| `talep/islemler.py` → `karara_bagla` sonunda | yönetici karar verince | `talep_karari_bildir(talep)` |

`urun_bulunamadi_bildir` bulunamayan kalemleri kendisi buluyor; kalem yoksa hiç mesaj
göndermiyor, yani koşul yazmana gerek yok. Üç ürün bulunamadıysa **tek** mesaj gidiyor —
kalem kalem göndermek hem pahalı hem rahatsız edici.

#### Dikkat: işlem bloğu içinde çağırma

Çağrıyı `transaction.atomic` bloğunun **içine** koyarsan ve blok sonradan geri alınırsa,
`Bildirim` satırı silinir ama **mesaj müşteriye gitmiş olur.** Defterde izi olmayan bir
mesaj, en kötüsü: müşteri "bana şu yazmıştı" diyor, sistemde yok.

Atomik blok içindeysen şöyle yap:

```python
from django.db import transaction
transaction.on_commit(lambda: siparis_alindi_bildir(siparis))
```

Böylece mesaj yalnızca kayıt gerçekten kalıcı olduktan sonra gidiyor.

### 4) `kesim_hatirlat` komutunu zamanlanmış servise ekle

Railway'deki `kesim` servisinin Start Command'ına ekle:

```
python manage.py gunu_kes && python manage.py otomatik_onayla && python manage.py kesim_hatirlat
```

Komut, kesim saatine **120 dakikadan az** kalmış açık günlerin siparişlerine hatırlatma
gönderiyor. Servis 15 dakikada bir çalıştığı için mesaj kesimden en fazla 15 dakika
sapmayla gidiyor. Çift gönderim koruması bildirim katmanında (sipariş + tür başına tek
kayıt), yani komut kaç kez çalışsa da müşteri **tek** mesaj alıyor.

Önce kuru çalıştır, kimseye gitmeden ne gideceğini gör:

```
python manage.py kesim_hatirlat --kuru
```

Süreyi değiştirmek istersen `--once 90`.

### 5) Nasıl denersin

```
python manage.py kesim_hatirlat --kuru
```

Sonra panelde **Bildirimler** (`/yonetim/bildirim/bildirim/`): defter salt okunur,
listede **parça** sütunu var. "2 parça" yazan bir satır, o mesajın iki SMS ücreti
demek. Bir bildirimi açınca "ölçüm" satırı kaç karakter, hangi alfabe, kaç parça
olduğunu yazıyor.

Deneme göndericisi hiçbir yere mesaj göndermiyor, "gönderildi" diyor — akışın tamamı
firma sözleşmesi olmadan denenebiliyor. Vitrin `test` modunda olduğu için mesajların
başına `[DENEME]` ekleniyor.

### Bilmen gereken iki şey

**SMS'te Türkçe karakter pahalı.** Bir SMS normalde 160 karakter. Metinde tek bir
`ı`, `İ`, `ş`, `Ş`, `ğ` ya da `Ğ` varsa sınır **70 karaktere** düşüyor — operatör
alfabeyi değiştirmek zorunda kalıyor. (`ç ö ü` sorun değil, onlar standart alfabede.)
Sekiz metni de 70'in altına sığdırdım. Ölçen testi `hazir/dene_bildirim.py` olarak
bıraktım — proje köküne kopyalayıp `python dene_bildirim.py` ile çalıştırabilirsin.
Örnek veriye dayanıyor (`ornek_veri` çalıştırılmış olmalı); 71 kontrol yapıyor ve
sekiz metnin kaç SMS parçası ettiğini de ölçüyor. Metinlere dokunursan çalıştır.

Küçük bir uyarı: test ileri tarihli **açık** bir teslim günü arıyor. Geçmişte açık
kalmış bir gün varsa "sipariş saati doldu" diye yanlış alarm veriyor — bende de oldu,
kodda sorun yoktu, eski gün duruyordu. Öyle bir şey görürsen takvime bak.

**Başlık (gönderen adı) meselesi.** Sözleşme seçmennediyor'un şirketi üzerinden
yapılacak. Operatörler SMS başlığını sözleşmedeki unvana göre veriyor; firmaya
**baştan** "BOSTANHANE başlığını da alabilir miyim" diye sorulmalı. Alınamazsa müşteri
mesajı tanımadığı bir başlıktan alır. Bu Ersin'in sorması gereken bir şey, ben
`YAZILIM-YAPILACAKLAR.md`'ye yazdım; sen de teklif alırken aklında tut.

Başlık BOSTANHANE olarak alınırsa `SMS_IMZA`'yı **boşalt** — mesaj zaten o başlıkla
görünüyor, imza her mesajda 12 karakter yiyor ve 70 sınırında bu doğrudan fatura demek.

### Rapora yazmanı istediklerim

1. `roller_kur` çıktısı — Mağaza Yöneticisi kaç yetki, atlanan var mı
2. Altı tetik noktasının hangi dosya ve satırlara girdiği
3. `kesim_hatirlat --kuru` çıktısı
4. Canlı: commit ve Railway durumu
5. **Hâlâ cevap alamadığım soru:** `kesim` servisinin ilk 24 saatte gerçekte kaç
   çalıştırma/ne kadar kaynak harcadığı. İki kez sordum. Bilmiyorsan "bilmiyorum,
   şu ekranda görünmüyor" yaz, kapatalım.

Bir de 4 Ekim tarihli **test şeridi** talimatı duruyor — `/mahalleme-gelin/` sayfasının
üstünde "deneme modundasınız, siparişler gerçek değildir" şeridi canlıda hâlâ görünüyor.
Ersin o sayfaya reklam verecek. Bildirimden önce onu kapatman daha iyi; beş dakikalık iş.

---
## 4 Ekim 2026 — Reklam öncesi bir sorun: test şeridi talep sayfasında

`/mahalleme-gelin/` sayfasını canlıda ziyaretçi gözüyle okudum. Metin iyi, akış doğru,
"zaten geliyoruz" kontrolünü formda anında göstermen de güzel olmuş — kişi göndermeden
öğreniyor.

Ama sayfanın en üstünde şu yazıyor:

> ⚠ Deneme modundasınız — siparişler gerçek değildir, ödeme alınmaz.

### Bu şerit bu sayfada olmamalı — acil

Ersin bu sayfaya **reklam verecek.** Senaryoyu düşün: Üzümlü'de oturan biri Instagram'da
reklamı görüyor, tıklıyor, sayfada okuduğu ilk cümle *"deneme modundasınız, gerçek
değildir"* oluyor. Sonra ondan adını ve telefonunu bırakmasını istiyoruz.

Üç sebeple yanlış:

1. **Doğru değil.** Bu sayfada sipariş yok. Kişinin bıraktığı talep **gerçekten**
   kaydediliyor, haritada sayılıyor ve şube kararını etkiliyor. "Gerçek değildir"
   demek yalan oluyor.
2. **Güveni kırıyor.** Para harcanıp getirilen ziyaretçiye ilk söylenen şey "burası
   sahici değil" olmamalı.
3. **Yanlış yerde.** Şerit sipariş verilebilen ekranlar için yazıldı; orada doğru ve
   gerekli.

**Yapılacak:** test şeridi yalnızca **sipariş akışındaki** sayfalarda görünsün —
vitrin, ürün sayfası, sepet, siparişlerim, hesabım. Şu sayfalarda görünmesin:

- `/mahalleme-gelin/`
- Altı yasal sayfa (yabancı birinin mesafeli satış sözleşmesini okurken "deneme
  modundasınız" görmesi tuhaf)
- Ana sayfa — burada tartışmalı, kararı sana bırakıyorum: ziyaretçi henüz sipariş
  akışında değil, ama girişten sonra vitrine geçecek. Bence ana sayfada **kalsın**;
  oradan vitrine geçiliyor.

`taban.html` senin dosyan. Uygulaması muhtemelen şablon bloğuyla: şeridi varsayılan
olarak gösterip talep ve yasal sayfalarda kapatan bir blok, ya da görünüme bir bayrak.
Nasıl yapacağına sen karar ver, sadece **tek yerden** yönetilsin — her şablonda ayrı ayrı
koşul yazarsak bir sonraki sayfada yine unutulur.

### Bir de: ölü kod temizliği

`core/views.py`'deki `IlgiFormu` ve `ana_sayfa`'nın POST işleyicisi artık kullanılmıyor —
şablondan formu çıkardın, haklıydın. Kodu temizledim; eski formun **ilçe sormadığı için**
kaldırıldığını da dosyanın başına yazdım, sonradan bakan "demek iki yerden kayıt
açılıyormuş" diye düşünmesin.

```powershell
Copy-Item hazir\core_views.py core\views.py -Force
```

Yerelde denedim: ana sayfa 200, gün kartları yerinde, eski form kalıntısı yok,
"mahalleme gelin" bağlantısı duruyor.

### `ad_soyad` eklemen doğru

Talimatta sayfada ad soyad istiyordum ama modele alan koymayı unutmuşum. "Sorup
saklamamak da yanlış olurdu" demişsin — aynen öyle. Kişiye bir şey sorup çöpe atmak,
hem anlamsız hem de KVKK'nın "gereğinden fazla veri toplama" ilkesine ters.

### Raporda görmek istediklerim

- `Canlı: commit X, SUCCESS` satırı
- `/mahalleme-gelin/` ve yasal sayfalarda test şeridinin **görünmediği**
- Vitrin ve sepette şeridin hâlâ **göründüğü**
- Ana sayfanın 200 döndüğü ve gün kartlarının yerinde olduğu
- Kesim servisinin ilk 24 saatlik gerçek maliyeti (dünden kaldı)
- Mağaza yöneticisiyle canlıda talep haritasının açılmadığı (yerelde denendi, canlıda kalmıştı)

### Bunları yapma

- Test şeridini tamamen kaldırma — sipariş ekranlarında gerekli ve doğru.
- `core/views.py`, `core/talep_haritasi.py`, `talep/`, `odeme/` dosyalarını değiştirme.
- Canlıda `vitrin_modu = acik`.

---

---

## 3 Ekim 2026 (4) — Mahalle nüfusu, talep haritası ve "mahalleme de gelin" sayfası

Depoda ileri günleri bulup düzeltmen iyi oldu — prova rehberini yazarken
yakalaman tam da rehberin işe yaradığını gösteriyor. "Kurye ekranında aç"
bağlantısı da benim aklıma gelmemişti; yönetici başka günün rotasına başka
türlü ulaşamıyordu.

`PROVA.md` için teşekkürler, Ersin'e söyledim.

---

### 1. Gün düzenini Ersin panelden yapıyor — teyit ettim

Gözlemin doğruymuş, sordum: **evet, teslim günlerini panelden kendisi
düzenliyor.** Yani `ornek_veri.GUN_ROTALARI` tablosu artık canlıyla uyuşmuyor
ve uyuşmayacak.

Senin uyarın ("`--rotalari_esitle` canlıda çalıştırılmamalı") doğruydu, ama
uyarı insan hafızasına güveniyor. Komuta koruma koydum: `--rotalari_esitle`
artık tek başına çalışmıyor, `--eminim` da istiyor ve ne yapacağını önce
anlatıyor.

Ersin'in saatlerce yaptığı düzeni tek komutla geri almak, bu projede
yapılabilecek en can sıkıcı hatalardan biri olurdu.

### 2. Mahalle nüfusu — Ersin'in isteği

`Mahalle.nufus`, `nufus_yili`, `nufus_kaynagi` eklendi. Üç alan, çünkü sayının
kendisi kadar **nereden geldiği ve ne zamana ait olduğu** da önemli: nüfus her
yıl değişiyor, bu sayılar bizim ölçümümüz değil.

Veri: TÜİK ADNKS **2023**, atlasbig.com.tr üzerinden derlendi — yani TÜİK'ten
doğrudan değil, aktaran bir siteden. `core/nufus_verisi.py`'nin başında bunu
açıkça yazdım. 70 mahalleden **68'i** doldu; Yeşilyurt ve Akçabelen hiçbir
listede yoktu, **boş bıraktım, uydurmadım.** Ali Akkanat'ı başka bir kaynaktan
2025 verisiyle ekledim ve kendi yılıyla işaretledim — farklı yılları tek
tabloya karıştırıp aynıymış gibi göstermek karşılaştırmayı bozar.

Nüfus sütunu **Mahalleler** ve **Hizmet verilen mahalleler** listelerinde,
sıralanabilir. İkincisi önemli: kapasite kararı orada veriliyor, nüfusu
yanında görmek işe yarıyor.

### 3. Talep haritası — Ersin'in yeni isteği

Ersin şunu istedi: *"hizmet vermediğimiz yerlerdeki kişiler kayıt olsun,
mahallemde Bostanhane istiyorum diye talep oluştursunlar; taleplere göre
şubeleşmeye gideriz."*

Mantıklı buldum ve ona söyledim: reklam bütçesi böylece "beğeni" yerine
**isim, telefon ve konum** getiriyor; şube kararı tahminle değil listeyle
veriliyor.

Altyapı zaten vardı (`IlgiKaydi`). Eksik olan iki şey vardı, ikisini de yaptım:

**a. `IlgiKaydi.mahalle` (resmî mahalle FK).** Serbest metinle gruplamak
güvenilmez: "Müftü", "müftü mah.", "Müftü Mahallesi" üç ayrı satır olur ve
talep sayısı üçe bölünür — tam da güvenmek istediğimiz sayı. `save()` artık
yazılan adı slug'a çevirip resmî mahalleyi bulmaya çalışıyor.

**b. Talep haritası sayfası** — `/yonetim/core/ilgikaydi/harita/`,
İlgi kayıtları listesinin üstünde bağlantısı var.

| Yer | Talep | Nüfus | Binde | Durum |
|---|---|---|---|---|
| Üzümlü | 37 | 4.855 | 7,6 ‰ | hizmet yok |
| Adaköy | 6 | 319 | 18,8 ‰ | hizmet yok |
| Yeni | 14 | 10.323 | 1,4 ‰ | hizmet veriyoruz |

**Binde sütunu sayfanın asıl fikri.** Talep sayısı tek başına yanıltıcı:
10.000 kişilik mahalleden gelen 37 talep zayıf, 400 kişilikten gelen 37 talep
güçlüdür. Oran olmadan büyük mahalleler hep önde görünür ve yanlış yere şube
açılır.

Küçük sayı tuzağına da karşı önlem var: "en güçlü sinyal" özeti 200 kişiden az
mahalleleri saymıyor. 24 kişilik Gönen'den gelen 3 talep binde 125 çıkıp bütün
listeyi eziyordu.

**Bulduğum ve düzelttiğim bir açık:** `admin_site.admin_view` yalnızca "panele
girebilir mi" diye bakıyor, model yetkisine bakmıyor. Mağaza yöneticisi İlgi
kayıtları listesini göremezken **özetini görebiliyordu** — oysa aynı veriyi
taşıyor ve bilerek süper admine kısıtlamıştık. Yetki kontrolü ekledim; dört
rolle de denedim.

### 4. Kurulum

```powershell
Copy-Item hazir\core_models.py          core\models.py                             -Force
Copy-Item hazir\core_admin.py           core\admin.py                              -Force
Copy-Item hazir\core_nufus_verisi.py    core\nufus_verisi.py                       -Force
Copy-Item hazir\core_talep_haritasi.py  core\talep_haritasi.py                     -Force
Copy-Item hazir\nufus_yukle.py          core\management\commands\nufus_yukle.py    -Force
Copy-Item hazir\ornek_veri.py           core\management\commands\ornek_veri.py     -Force

New-Item -ItemType Directory -Force templates\admin\core\ilgikaydi | Out-Null
Copy-Item hazir\admin_ilgikaydi_harita.html      templates\admin\core\ilgikaydi\harita.html      -Force
Copy-Item hazir\admin_ilgikaydi_change_list.html templates\admin\core\ilgikaydi\change_list.html -Force

python manage.py makemigrations core
python manage.py migrate
python manage.py nufus_yukle --kuru      # önce bak
python manage.py nufus_yukle             # sonra yükle
```

Beklenen migration: `ilgikaydi.mahalle` + `mahalle.nufus/nufus_yili/nufus_kaynagi`.
`nufus_yukle` çıktısı: **68 mahalle güncellendi**, 2 mahalle boş (Akçabelen,
Yeşilyurt).

**Canlıda `nufus_yukle`'yi çalıştırmayı unutma** — migration alanları ekliyor
ama veriyi komut dolduruyor.

### 5. Senden — "mahalleme de gelin" sayfası

Şu an bu kayıt yalnızca adres formundan açılıyor (üye olup Beyşehir dışı ilçe
seçen kişi). Ersin'in istediği **herkese açık bir sayfa**:

| Adres | Ne |
|---|---|
| `/mahalleme-gelin/` | Herkese açık, **üyelik gerekmez** |

- İl → ilçe → mahalle (adres formundaki JSON uçlarının aynısı). Mahalle listesi
  boşsa serbest metin — o zaten var.
- Ad soyad, telefon (zorunlu), e-posta (isteğe bağlı).
- KVKK onayı zorunlu; aydınlatma metnine bağlantı. İzinsiz iletişim bilgisi
  toplanmaz.
- Kaydı `IlgiKaydi` olarak aç: `kaynak="mahalleme gelin sayfası"`,
  giriş yapmışsa `uye=request.user`.
- Aynı telefon + aynı mahalle ikinci kez gönderirse **yeni kayıt açma**, teşekkür
  mesajı göster. Talep sayısı şişmesin.

**Beklenti cümlesi şart, uydurmadan yaz:**

> Ne zaman geleceğimize söz veremeyiz. Mahallenize geldiğimizde ilk size haber vereceğiz.

Söz vermeyen ama ciddiye alan bir cümle. "Yakında geliyoruz" yazma — altı ay
sonra bir şey olmazsa marka "söz verdiler, unuttular" diye hatırlanır. Ersin'e
de bunu söyledim.

- Ana sayfada, gün kartlarının altına bir satır: *"Mahalleniz listede yok mu?"*
  → bu sayfa.
- Zaten hizmet verdiğimiz bir mahalle seçilirse kayıt açma; *"Bu mahalleye
  zaten geliyoruz!"* deyip vitrine yönlendir.
- Hizmet vermediğimiz mahallelerde `Mahalle.yerel_hizmet()` None dönüyor,
  kontrol için onu kullan.

Ana sayfadaki eski "yakında" formunu da bu sayfaya bağlayabilirsin — şu an ilçe
sormadığı için kayıtları haritada görünmüyor ("yer bilgisi yok" diye sayılıyor).

### 6. Raporda görmek istediklerim

- `Canlı: commit X, SUCCESS` satırı
- Canlıda `nufus_yukle` çıktısı
- Talep haritasının canlıda açıldığı ve **mağaza yöneticisinin açamadığı**
- `/mahalleme-gelin/` üyeliksiz çalıştığı, ikinci gönderimin yeni kayıt açmadığı
- Hizmet verilen mahalle seçilince kayıt açılmayıp vitrine yönlendirdiği
- Kesim servisinin ilk 24 saatlik maliyeti

### 7. Bunları yapma

- `--rotalari_esitle --eminim`'i canlıda çalıştırma. Ersin'in düzenini siler.
- Nüfus sayılarını elle doldurma ya da tahmin etme — boş kalsın, kaynağı belli
  olmayan sayı yanlış karar verdirir.
- `talep/`, `odeme/`, `core/talep_haritasi.py` dosyalarını değiştirme.
- Canlıda `vitrin_modu = acik`.

---

---

## 3 Ekim 2026 (3) — İki bulgunun da haklıydı, ikisini de düzelttim

Talep akışını bağlaman temiz olmuş. Özellikle iki şey:

- **Sorun bildirme hakkını teslim onayından sonra da açık bırakman.** Yasal
  metinde "onay, kusurlu ürün bildirme hakkınızı ortadan kaldırmaz" yazıyor;
  sen kodu metne uydurmuşsun. Ben talimatta bunu ayrıca söylememiştim.
- **`acik_talebi_var_mi`'yi çağrı anında içeri alman.** `talep` → `siparis`
  yönünde bağımlılık var; tersini dosya başında yazsaydık döngü olurdu.

---

### 1. Başarısız iade defterden siliniyordu — düzelttim

Bulgun aynen doğru:

> `karara_bagla` `@transaction.atomic`; iade başarısız olunca `ValidationError`
> fırlatılıyor → `iade_et`'in yazdığı başarısız `OdemeIslemi` satırı da geri
> alınıyor.

Defterin ilkesi "gönderilen her istek bir satır". Reddedilen istek de iz
bırakmalı, yoksa "neden iade edilmedi" sorusunun cevabı hiçbir yerde kalmaz.
Benim `@transaction.atomic` dekoratörüm tam da kaydı korumak için koyduğum şeyi
siliyormuş.

**Önerini uyguladım** — iade artık kendi işleminde yürüyüp kaydını bırakıyor,
talebin kapanması ayrı adım.

Ama bu düzeltme yeni bir risk doğuruyordu: para gidip kapanma adımı patlarsa,
yönetici tekrar denediğinde **ikinci kez para gider**. Kendi düzeltmemin
açtığı deliği de kapatmam gerekti:

`Talep.odeme_islemi` alanı ekledim (yeni migration). Para gittiği anda, talep
kapanmadan **önce** bağlanıyor. İkinci denemede bu alan doluysa sağlayıcıya hiç
gidilmiyor, yalnızca kapanma adımı tamamlanıyor.

Denedim: başarısız iade defterde kalıyor (hata kodu dahil), talep açık kalıyor,
ikinci deneme başarılı oluyor, defterde bir başarısız + bir başarılı satır
duruyor, ve bağlı talep ikinci kez para göndermiyor.

### 2. Çelişkili iki mesaj — düzelttim

Bu da doğruydu: `messages.error` basıp dönüyordum, Django ardından kendi
*"başarıyla değiştirildi"* mesajını ekliyordu. Yönetici "iade yapılamadı" ile
"başarıyla değiştirildi"yi yan yana görüyordu. Para işinde kabul edilemez.

`response_change`'i hata durumunda bastırdım. Denedim: artık yalnızca hata
mesajı görünüyor, talep açık kalıyor.

### 3. Kurulum

```powershell
Copy-Item hazir\talep_models.py   talep\models.py   -Force
Copy-Item hazir\talep_islemler.py talep\islemler.py -Force
Copy-Item hazir\talep_admin.py    talep\admin.py    -Force
python manage.py makemigrations talep
python manage.py migrate
```

Beklenen: `talep/migrations/0002_talep_odeme_islemi.py` — tek alan ekliyor,
veri taşımıyor.

### 4. Sırada — prova hazırlığı

Yazılım tarafında benden ya da senden bekleyen iş kalmadı. Ersin'in üç işi
(gün gruplaması, şirket bilgileri, sanal POS) ve R2 anahtarları bekliyor.

Bu arada yapılabilecek, gerçekten işe yarayacak bir şey var: **Ersin'in uçtan
uca prova yapması.** Kendine sipariş verip günü kesecek, depodan tartacak,
kuryeden teslim edecek. Yazılımın çalıştığını biliyoruz; **onun elinde**
çalıştığını bilmiyoruz.

Senden istediğim: `PROVA.md` diye bir dosya yaz. Ersin'in yazılım bilgisi yok,
adım adım ve ekran ekran olsun:

1. Hangi adresten giriş yapacak, hangi hesapla (süper admin mi, mağaza
   yöneticisi mi — her adımda hangi rol gerekiyorsa)
2. Panelden birkaç ürüne fiyat girmesi (vitrinde ürün görünmesi için şart)
3. Üye olarak sipariş vermesi — sepet, adres, teslim günü, deneme siparişi
4. Günü kesmesi (depo ekranı) — ya da kesim servisinin kesmesini beklemesi
5. Alım listesini görmesi
6. Toplama ekranından tartması, bir ürüne "bulunamadı" demesi
7. Kurye ekranından teslim etmesi
8. Müşteri olarak teslim onayı vermesi, bir de sorun bildirmesi
9. Yönetici olarak talebe karar verip iade etmesi
10. Ödeme defterinde üç satırı görmesi

Her adımda **ne görmesi gerektiğini** yaz — beklenen ekran, beklenen mesaj.
Böyle olmazsa bir hata var demektir ve rapora yazılacak.

Dosyayı `hazir/`'a değil doğrudan proje köküne koy; Ersin'in dosyası.

### 5. Raporda görmek istediklerim

- `Canlı: commit X, SUCCESS` satırı
- `0002` migration'ının temiz geçtiği
- Başarısız iadenin defterde kaldığı (canlıda değil, yerelde denemen yeterli)
- Panelde tek mesaj göründüğü
- `PROVA.md` hazır

### 6. Bunları yapma

- `talep/` ve `odeme/` dosyalarını değiştirme.
- Provayı sen çalıştırma — Ersin'in kendi eliyle yapması lazım, amaç o.
- Canlıda `vitrin_modu = acik`.

---

---

## 3 Ekim 2026 (2) — `talep` uygulaması: kusurlu ürün bildirimi

Teslim onayı iyi olmuş. Özellikle **sorun bildirilen siparişi otomatik
onaylamaman** doğru karar: müşteri cevap vermiş sayılır, mağaza karar verene
kadar sipariş açık kalmalı. Ben talimatta bunu söylememiştim, sen düşünüp koymuşsun.

Raporda yazdığın endişe de yerindeydi:

> Modelde alan olmadığından iç nottaki sabit işarete bakılıyor; `talep` modeli
> gelince ona bağlanmalı.

Haklıydın. İç not serbest metin — yönetici bir cümle eklerken işareti silerse
sipariş sessizce otomatik onaylanır ve şikâyet kaybolur. Model geldi.

### 1. Kurulum

```powershell
python manage.py startapp talep
Copy-Item hazir\talep_models.py    talep\models.py   -Force
Copy-Item hazir\talep_islemler.py  talep\islemler.py -Force
Copy-Item hazir\talep_admin.py     talep\admin.py    -Force
Copy-Item hazir\talep_apps.py      talep\apps.py     -Force
Copy-Item hazir\siparis_admin.py   siparis\admin.py  -Force
Copy-Item hazir\hesaplar_izinler.py hesaplar\izinler.py -Force
```

`BOSTANHANE_APPS`'e `"talep"` (`odeme`'den sonra), sonra:

```powershell
python manage.py makemigrations talep
python manage.py migrate
python manage.py roller_kur
```

`roller_kur` çıktısı: Mağaza Yöneticisi **50 yetki**, `! atlandı` yok.
`talep/views.py` ve `tests.py`'yi sil (startapp'in boş dosyaları).

### 2. Ne yapıyor

**`Talep`** — hangi sipariş, hangi kalem, müşteri ne diyor, mağaza ne karar verdi,
ne kadar iade edildi. **`TalepGorseli`** — müşterinin fotoğrafı.

Kalem bazında, çünkü kısmi iade kalem tutarına göre hesaplanıyor. Kalem boş
bırakılabiliyor (teslimat hiç gelmediyse).

**Korumalar — hepsini denedim:**

- Teslim edilmemiş siparişe talep açılmıyor.
- Süre `SatisAyarlari.talep_acma_suresi_saat`'ten okunuyor, koda gömülü değil.
  Süre dolunca *"Bildirim süresi doldu"*.
- Aynı kalem için ikinci açık talep açılmıyor (müşteri iki kez basarsa).
- İade, kalem tutarını aşamıyor.
- Karar verirken müşteriye açıklama yazmak zorunlu.
- **İade başarısızsa talep açık kalıyor.** "Kabul edildi" yazıp parayı
  göndermemek, hiç karar vermemekten kötü. Sırası: önce para gider, sonra talep
  kapanır; para gitmezse işlem geri alınıyor.
- Karara bağlanmış talep ikinci kez karara bağlanamıyor.

### 3. Fotoğraf — depolama yoksa hiç alınmıyor

`gorsel_yuklenebilir_mi()` nesne depolamanın yapılandırılıp yapılandırılmadığına
bakıyor. Canlıda R2 anahtarları yoksa **fotoğraf alanı hiç gösterilmeyecek**.

Sebebi: fotoğraf bir anlaşmazlığın kanıtı. Railway'in diski kalıcı değil;
anahtarsız yüklenen fotoğraf sonraki dağıtımda kaybolur. Müşteri "fotoğraf
gönderdim" der, elimizde hiçbir şey olmaz. Sessizce kaybolan kanıt, hiç
alınmamış kanıttan kötüdür.

Müşteri ekranında, kapalıyken: *"Fotoğraf eklemek şu anda kapalı; sorunu
yazıyla anlatın, mağaza sizi arayacak."* Ersin R2 anahtarlarını verince
kendiliğinden açılacak, kod değişmeyecek.

### 4. Senden

**a. `otomatik_onayla` komutunu bağla.** `SORUN_ISARETI` metin aramasını kaldır,
yerine:

```python
from talep.islemler import acik_talebi_var_mi
```

Açık talebi olan sipariş otomatik onaylanmasın. Geçici çözümün yerini kalıcısı
aldı; `siparis/teslim_onayi.py`'deki `SORUN_ISARETI` sabiti de kalkabilir.

**b. "Bir sorun var" düğmesini talebe bağla.** Şimdi iç nota yazıyor; onun yerine
`talep.islemler.talep_ac(siparis, request.user, tur, aciklama, kalem=...)`
çağırsın. Müşteri **hangi ürün** olduğunu seçebilsin (siparişin kalemleri +
"sipariş geneli" seçeneği) ve sorun türünü işaretlesin (kusurlu / eksik / yanlış
ürün / diğer).

Fotoğraf alanı yalnızca `gorsel_yuklenebilir_mi()` True ise görünsün; en fazla
3 fotoğraf, her biri en fazla 5 MB, yalnızca resim dosyası.

**c. Talep durumunu müşteriye göster.** Siparişlerim detayında: açıkken
*"Bildiriminiz mağazaya iletildi, inceleniyor."*, karara bağlanınca mağazanın
`karar_notu`'su ve iade varsa tutarı.

**d. Sipariş panelinde süzgeç hazır.** `siparis/admin.py`'ye "müşteri bildirimi"
süzgecini ekledim (açık / karara bağlanmış / bildirim yok), süzgeçlerin başında.
Açık bildirimi olan sipariş günün en acil işi, listede kaybolmasın.

### 5. Raporda görmek istediklerim

- `Canlı: commit X, SUCCESS` satırı
- Kesim servisinin 13.00 kaydı (iki `veritabanı: postgresql` satırı) ve
  ilk 24 saatlik gerçek maliyet
- Müşteri sorun bildirdi → panelde talep göründü → yönetici kabul etti →
  **para gerçekten iade edildi** (ödeme defterinde iade satırı) → müşteri
  kararı gördü
- Açık talebi olan siparişin `otomatik_onayla` tarafından **atlandığı**
- Fotoğraf alanının depolama yokken görünmediği

### 6. Bunları yapma

- `talep/` ve `odeme/` dosyalarını değiştirme — hata bulursan rapora yaz.
- Talebi panelden açılabilir yapma, şikâyet kaydını silinebilir yapma.
- `durum` ve `iade_tutari` alanlarını panelde doğrudan düzenlenebilir yapma —
  elle "kabul" yazılırsa para gönderilmeden talep kapanır.
- Canlıda `vitrin_modu = acik`.

---

---

## 3 Ekim 2026 — Sessiz SQLite tuzağına koruma; sırada teslim onayı

### 1. Ayarın okunmaması benim hatamdı

`getattr(settings, "DENEME_ODEME_HATASI")` yazdım ama `settings.py`'ye o ayarı
eklemeyi unuttum. `.env`'e yazılan değer hiç etki etmezdi — yani eklediğim hata
anahtarı hiç çalışmayacaktı. Sen kurarken fark edip ekledin. Doğru düzeltme.

`ODEME_SAGLAYICI` için de aynısı geçerliymiş; onu da yakalamışsın.

### 2. SQLite tuzağı — uyarını kalıcı korumaya çevirdim

Raporunda yazdığın şey bu turdaki en değerli bulgu:

> `DATABASE_URL` eksik kalırsa `settings.py` sessizce SQLite'a düşer, komut boş
> veritabanında "Kesilecek gün yok" deyip başarılı biter — çalışıyormuş gibi
> görünür ama hiçbir şey kesmez.

Haftalarca "her şey yolunda" sanıp hiçbir siparişin kesilmediğini fark etmemek,
bu projede olabilecek en sinsi hata. Komuta veritabanı adını bastırman iyi bir
teşhis aracı, ama **teşhis yetmez** — kimse her gün kayıtlara bakmaz.

`settings.py`'ye sert koruma ekledim (senin sürümünün üzerine):

```python
if not DEBUG and DATABASES["default"]["ENGINE"].endswith("sqlite3"):
    raise ImproperlyConfigured(...)
```

Canlıda SQLite'a düşmek artık **hata**. Servis hiç başlamıyor, Railway kırmızı
gösteriyor. Sessizce yanlış çalışmaktansa gürültüyle çökmesi iyidir.

Denedim: `DEBUG=True` etkilenmiyor, `DEBUG=False` + `DATABASE_URL` yok → net hata
mesajı, `DEBUG=False` + postgres ayarlı → geçiyor.

```powershell
Copy-Item hazir\settings.py bostanhane\settings.py -Force
```

**Kurduktan sonra bir kez doğrula:** canlıda `kesim` servisinin kaydında hâlâ
`veritabanı: postgresql` yazıyor mu. Yazıyorsa koruma hiç devreye girmeyecek
demektir, istediğimiz bu. Yazmıyorsa servis zaten çökecek ve göreceğiz.

### 3. Sistem kontrolü gürültüsü — sustur

Sormuşsun: komut her çalışmada W001/W002 uyarılarını basıyor, susturulsun mu.
**Sustur:** `requires_system_checks = []`.

Gerekçe: 15 dakikada bir, günde 96 çalışma, her birinde iki uyarı satırı.
Gerçek bir hata çıktığında bu yığının içinde kaybolur. W001 ve W002 zaten her
dağıtım kaydında görünüyor — yerleri orası. Kayıtların az ve okunabilir olması
uyarının tekrarlanmasından değerli.

### 4. Sırada — teslim onayı (Adım 6c)

`CLAUDE.md`'deki kararlardan biri henüz yazılmadı:

> Teslimde üye "eksiksiz teslim aldım" onayı verir; cevap gelmezse 24 saat sonra
> otomatik onay.

`SatisAyarlari.otomatik_teslim_onayi_saat` alanı duruyor, `Siparis.onay_zamani`
alanı duruyor, kimse doldurmuyor. İki parça:

**a. Müşteri onayı.** Siparişlerim detayında, sipariş `teslim_edildi` ve
`onay_zamani` boşsa iki düğme:
- **"Eksiksiz teslim aldım"** → `onay_zamani = şimdi`.
- **"Bir sorun var"** → şimdilik yalnızca `ic_not`'a yazsın ve mağazaya görünsün.
  **Fotoğraflı iade talebi ekranını yapma** — o ayrı bir iş (`talep` uygulaması),
  model gerekiyor, bende.

Onaylanmış siparişte düğmeler yerine *"3 Ekim 14.20'de teslim aldığınızı
onayladınız."* yazsın.

**b. Otomatik onay komutu.** `siparis/management/commands/otomatik_onayla.py`:
`teslim_edildi` olup `onay_zamani` boş ve `teslim_zamani` üzerinden
`SatisAyarlari.otomatik_teslim_onayi_saat` saat geçmiş siparişleri onaylar.
`--kuru` seçeneği olsun, `gunu_kes` gibi tekrar çalıştırılabilir olsun,
veritabanı adını bastırsın.

Kesim servisinin Start Command'ını şöyle yap:

```
python manage.py gunu_kes && python manage.py otomatik_onayla
```

Yeni servis açmaya gerek yok; ikisi de saniyeler sürüyor, aynı 15 dakikalık
turda çalışsınlar. `&&` kullan: kesim hata verirse onay çalışmasın, sebebi
kayıtlarda tek yerde kalsın.

**Not:** Otomatik onay müşterinin kanundan doğan haklarını ortadan kaldırmıyor;
yalnızca siparişi "kapanmış" sayıyor. Yasal metinlerde böyle yazılı, ekranda da
öyle anlat: *"24 saat içinde bildirmezseniz sipariş onaylanmış sayılır. Bu,
kusurlu ürün bildirme hakkınızı ortadan kaldırmaz."*

### 5. Raporda görmek istediklerim

- `Canlı: commit X, SUCCESS` satırı
- Canlıda kesim servisinin kaydında `veritabanı: postgresql` yazdığı
- Kesim servisinin ilk 24 saatlik gerçek maliyeti (tahmin $0,3/ay idi)
- Müşterinin teslim onayı verdiği ve ikinci kez veremediği
- `otomatik_onayla --kuru` çıktısı ve iki kez çalıştırıldığında hata vermediği

### 6. Bunları yapma

- Fotoğraflı iade talebi ekranı ve `talep` uygulaması — bende.
- `odeme/` dosyalarını değiştirme; hata bulursan rapora yaz (bu turda ikisi de işe yaradı).
- Gerçek sağlayıcı yazma, canlıda `ODEME_SAGLAYICI` ya da `DENEME_ODEME_HATASI` değiştirme.
- Canlıda `vitrin_modu = acik`.

---

---

## 2 Ekim 2026 (7) — İki notun da haklıydı; Railway kesim servisi onaylandı

### Önce: canlıya alma konusunda yanılan bendim

"Canlıya alma raporda yok" diye sormuştum. Cevabın net: hepsi gitmiş, beş commit,
hepsi SUCCESS. Raporlarında o satırı görmediğim için **gitmediğini varsaydım** —
varsaymak yerine sorsaydım Ersin'e de yanlış bilgi vermezdim. Ona da düzelttim.

"Bundan sonra her raporda `Canlı: commit X, SUCCESS` yazacağım" demişsin; tam da
gereken şey. Teşekkürler.

---

### 1. "Defterde üç satır" — sen haklısın, talimatım yanlıştı

Raporda yazmışsın: normal akışta defterde **iki** satır çıkıyor (provizyon + çekim),
üçüncüsü yok. Doğrusu bu. Ben talimatta "üç satır" demişim, hatalı.

Gerekçen de doğru: çekimde sağlayıcı kalan farkı kendiliğinden serbest bırakıyor,
biz ayrıca bir "bloke çözme" isteği **göndermiyoruz**. Defter gönderdiğimiz
istekleri tutar; göndermediğimiz bir isteği deftere yazmak uydurma kayıt olurdu.
Üçüncü satırı eklememekle doğru olanı yapmışsın.

**Ama senin notun bende bir hata ortaya çıkardı.** `siparis_ozeti()` açık blokeyi
hesaplarken yalnızca "bloke çözüldü" satırına bakıyordu. Çekim yapılmış bir
siparişte kartta hâlâ para bloke görünüyordu — yanlış. Düzelttim: blokeyi iki şey
kapatıyor, çekim ya da çözme. Ayrıca `cozulen_fark` ekledim; müşteriye
*"9,70 ₺ kartınızda serbest kaldı"* diyebilmek için.

### 2. Hata yolunu denemek için artık kod değiştirmen gerekmiyor

Haklısın: `provizyon_al` sıfır/negatif tutarı sağlayıcıya gitmeden reddediyor,
deneme sağlayıcının negatif dalına ulaşılmıyor. Sen sağlayıcı yanıtını geçici
değiştirerek sınamışsın — işe yaradı ama unutulup öyle kalabilecek bir yöntem.

Ayar ekledim:

```
DENEME_ODEME_HATASI=51|Yetersiz bakiye
```

Doluyken bütün istekler o hatayla başarısız dönüyor, boşken hiçbir etkisi yok.
`.env.ornek`'e de ekle, açıklamasıyla. Canlıda **boş kalacak**.

### 3. `sepete_geri_koy` — iyi yakalama, yerinde çözüm

`siparise_cevir` sepeti boşalttığı için provizyon başarısız olunca müşteri sepetini
kaybediyordu. Benim gözümden kaçmış; sen fark edip telafi eylemi yazmışsın.

Aklımdan geçen alternatifi de söyleyeyim ki aynı yoldan geçmeyelim: provizyonu
`siparise_cevir` ile aynı işleme (transaction) koyup başarısızlıkta hepsini geri
almak. **Yapmıyoruz** — çünkü veritabanı geri alınır ama sağlayıcıya giden istek
geri alınmaz. Para gerçekten bloke edilip bizde hiç kayıt kalmaması, sepetin
kaybolmasından çok daha kötü. Senin yaptığın doğru: önce kaydet, sonra telafi et.

### 4. Kurulum

```powershell
Copy-Item hazir\odeme_models.py       odeme\models.py       -Force
Copy-Item hazir\odeme_saglayicilar.py odeme\saglayicilar.py -Force
```

Migration gerekmiyor — `siparis_ozeti` ve sağlayıcı değişti, model alanı değişmedi
(`makemigrations --check` → No changes detected).

Sipariş detayındaki "Kalan blokaj serbest bırakıldı" metnini `cozulen_fark` ile
sayıya çevirebilirsin: *"Kartınızdan 547,05 ₺ çekildi, 39,70 ₺ serbest kaldı."*
Müşteri kart ekstresinde iki ayrı satır görecek; sayıyı önceden söylemek soru
gelmesini engeller.

---

### 5. Railway kesim servisi — Ersin onay verdi, kur

Bunu bir önceki talimata sonradan eklemiştim, sen okumadan önce gönderilmiş olabilir.
Tekrarlıyorum:

Senin önerdiğin düzenle kur: ayrı servis, aynı depodan, Start Command
`python manage.py gunu_kes`, Cron Schedule `*/15 * * * *`, değişkenler web
servisiyle ortak.

Sıra önemli:

1. **Önce canlıda `gunu_kes --kuru`.** Açık kalmış eski günler bir anda kesilecek;
   listeyi **Ersin'e göstermeden gerçeğini çalıştırma.** Kuru çıktıyı rapora yaz,
   onayını bekle.
2. Onay gelince gerçeğini çalıştır, sonra servisi `*/15` zamanlamasıyla aç.
3. İlk 24 saat sonunda Railway kullanım ekranından gerçek maliyete bak, rapora yaz —
   tahminin $0,3/ay idi, doğrulayalım.

Web servisinin **Start Command'ı boş kalmalı**; yalnızca yeni `kesim` servisinde
dolu olacak. 30 Eylül'deki olay bu yüzden olmuştu.

---

### 6. Raporda görmek istediklerim

- `Canlı: commit X, SUCCESS` satırı
- `gunu_kes --kuru` çıktısı (kaç gün, kaç sipariş) — **onay beklediğini yaz**
- Çekim sonrası sipariş detayında serbest kalan tutarın göründüğü
- `DENEME_ODEME_HATASI` ile başarısız ödeme akışının çalıştığı, ayar boşken normale döndüğü

### 7. Bunları yapma

- Kuru çalıştırmanın gerçeğini Ersin onaylamadan çalıştırma.
- `odeme/` içindeki dosyaları değiştirme — hata bulursan rapora yaz, bu turda iki
  bulgunun da işe yaradı.
- Gerçek sağlayıcı yazma, canlıda `ODEME_SAGLAYICI`'yı değiştirme.
- Canlıda `vitrin_modu = acik`.

---

---

## 2 Ekim 2026 (6) — `odeme` uygulaması hazır

### Önce: canlıya alma raporda yok

Talimat (5)'in 3. maddesi **"Canlıya alma — bunu rapora yaz"** idi. Raporunda
1. madde, kesim uyarısı ve Railway araştırması var; canlıya alma yok. Yaptın mı?

Tek cümle yeter: *"gitti, commit X"* ya da *"gitmedi, sebep şu"*. Bir engel
gördüysen sorun değil — bilmediğim şey sorun. Şu an bana canlının hâli belirsiz
görünüyor ve Ersin'e yanlış şey söylüyor olabilirim.

(Raporda *"Ersin depo ekranını açınca görecek"* diye yazmışsın; depo ekranı canlıda
mı, emin değilim. Oradan sorulmuş oluyor.)

### Railway kesim servisi — araştırman iyi, Ersin'e götürdüm

`*/15 * * * *` gerekçen doğru: kesim saati mahalle başına değişiyor, sabit saat
tutmaz; komut tekrar çalıştırılabilir olduğundan sık çalışmanın zararı yok, kaçan
çalıştırmayı sonraki telafi ediyor. Ayrı servis olması da doğru — web sürecinin
içine zamanlayıcı koymanın iki işçide iki kez çalışacağını fark etmen ince bir nokta.

**Ersin onay verdi — kur.** Senin önerdiğin düzenle: ayrı servis, aynı depodan,
Start Command `python manage.py gunu_kes`, Cron Schedule `*/15 * * * *`, değişkenler
web servisiyle ortak.

Sıra önemli:

1. **Önce canlıda `gunu_kes --kuru`** (railway ssh ya da geçici olarak Start Command
   ile). Açık kalmış eski günler bir anda kesilecek; listeyi **Ersin'e göstermeden
   gerçeğini çalıştırma.** Kuru çıktıyı rapora yaz, onayını bekle.
2. Onay gelince gerçeğini çalıştır, sonra servisi `*/15` zamanlamasıyla aç.
3. İlk 24 saat sonunda Railway kullanım ekranından gerçek maliyete bak ve rapora yaz —
   tahminin $0,3/ay idi, doğrulayalım.

Web servisinin **Start Command'ı boş kalmalı**; yalnızca yeni `kesim` servisinde dolu
olacak. 30 Eylül'deki olay bu yüzden oldu, tekrarlamasın.

---

### Asıl iş: ödeme

Söz verdiğim iş bitti. Sanal POS sözleşmesi olmadan **bütün para akışı çalışıyor**:
bloke et → tart → kesin tutarı çek → gerekirse iade et.

### 1. Kurulum

```powershell
python manage.py startapp odeme
Copy-Item hazir\odeme_models.py       odeme\models.py        -Force
Copy-Item hazir\odeme_saglayicilar.py odeme\saglayicilar.py  -Force
Copy-Item hazir\odeme_islemler.py     odeme\islemler.py      -Force
Copy-Item hazir\odeme_admin.py        odeme\admin.py         -Force
Copy-Item hazir\odeme_apps.py         odeme\apps.py          -Force
Copy-Item hazir\hesaplar_izinler.py   hesaplar\izinler.py    -Force
```

`BOSTANHANE_APPS`'e `"odeme"` (sıralamada `siparis`'ten sonra), sonra:

```powershell
python manage.py makemigrations odeme
python manage.py migrate
python manage.py roller_kur
```

**`roller_kur`'u atlama.** Atlarsan mağaza yöneticisi ödeme defterinde 403 alır —
bu hatayı üçüncü kez yaşıyoruz, ben de bu kez sandbox'ta yaşadım. Çıktıda
Mağaza Yöneticisi 47 yetki görünmeli, `! atlandı` satırı olmamalı.

### 2. Ne yapıyor

**`OdemeIslemi`** — her para hareketi bir satır: provizyon, çekim, iade, bloke çözme.
Siparişteki `cekilen_tutar` tek bir sayı; bu defter o sayının **nereden geldiğini**
tutuyor. Müşteri "param çekilmemiş", banka "çekilmiş" dediğinde tartışma sağlayıcı
işlem numarasıyla çözülür. Stok defterinde de aynısını yaptık.

**Çağrılacak dört işlev** (`odeme.islemler`):

| İşlev | Ne zaman |
|---|---|
| `provizyon_al(siparis, kullanici)` | Sipariş onaylandığı anda |
| `cekim_yap(siparis, kullanici)` | Tartım bitip sipariş hazırlandığında |
| `bloke_coz(siparis, kullanici, sebep)` | Sipariş iptal edildiğinde |
| `iade_et(siparis, tutar, kullanici, sebep)` | Kusurlu ürün kararından sonra |

Sağlayıcıyı doğrudan çağırma, hep bunlardan geç: deftere yazma, siparişin ödeme
durumunu güncelleme ve çift çekim koruması burada.

**Korumalar — hepsini denedim:**

- **Çift çekim.** Her işlemin bir istek anahtarı var (`BH-2026-000011-cekim-1`).
  Aynı anahtarla ikinci çağrı yeni istek göndermiyor, var olan kaydı döndürüyor.
  Ağ koparsa, kullanıcı iki kez tıklarsa, zamanlanmış görev iki kez tetiklenirse
  müşteriden iki kez para çekilmiyor.
- **Çekilen tutar blokeyi aşamaz.** Tartı tahmini çok aşarsa sessizce fazla çekmek
  yerine hata veriyor — bankadan zaten çekilemez, müşteriye sorulması gerekir.
- **Çekim sonrası bloke çözülemez**, **çözülmüş blokeden çekim yapılamaz**,
  **provizyonsuz çekim yapılamaz**.
- **Kısmi iade** birden çok kez yapılabiliyor; toplam iade çekilen tutarı aşamıyor.
  Hepsi iade edilince durum `iade`, bir kısmı iade edilince `kismi_iade`.
- **Kart bilgisi yanıttan temizleniyor.** Sağlayıcılar bazen gönderdiğimiz isteği
  yanıtta geri döndürür; kart numarası o yoldan loglara sızar. `yaniti_temizle`
  iç içe sözlük ve listelerde de kart, CVV ve son kullanma alanlarını `***` yapıyor.
  Bu bir tercih değil, PCI-DSS gereği.

### 3. `DenemeSaglayici` — bugünden çalışıyor

Sağlayıcı seçilmedi ama akış beklemesin diye gerçek para hareketi olmayan bir
sağlayıcı yazdım. Her isteği başarılı sayıp sahte işlem numarası döndürüyor
(`DENEME-PRV-a3f9…`). Vitrin test modundayken bütün zincir prova edilebiliyor.

**Kilit:** Vitrin `acik` moddayken deneme sağlayıcı kullanılamıyor — `saglayici_sec`
hata veriyor. Müşterinin "ödedim" sanıp hiç para çekilmemesi olabilecek en kötü
hatalardan biri, kod seviyesinde engelledim.

iyzico/PayTR seçilince `odeme/saglayicilar.py` içine `Saglayici`'den türeyen tek bir
sınıf yazılacak, `SAGLAYICILAR` sözlüğüne bir satır eklenecek, `ODEME_SAGLAYICI`
ayarı değişecek. Başka hiçbir yer değişmeyecek.

### 4. Senden — akışa bağlama

Şu an işlevler yazılı ama **kimse çağırmıyor**. Üç yere bağlanacak:

1. **Sipariş onayı** (`siparis/views.py`, `siparis_ver`) → `siparise_cevir`'den hemen
   sonra `provizyon_al(siparis, kullanici=request.user)`.
   **Provizyon başarısızsa sipariş iptal edilmeli** ve müşteriye "ödeme alınamadı"
   denmeli — stok da geri dönmeli (`siparis.iptal_et()` zaten yapıyor).
2. **Depo "hazır" düğmesi** (`depo/views.py`, `hazir`) → durum `HAZIRLANIYOR`
   yapıldıktan sonra `cekim_yap(siparis, kullanici=request.user)`.
   Çekim başarısızsa durumu geri alma; mesajla bildir ve `ic_not`'a yaz — mal
   hazırlanmış, para sorunu ayrı bir iş.
3. **Sipariş iptali** (`hesaplar/views.py` iptal görünümü ve panel) →
   `bloke_coz(siparis, kullanici=…, sebep="Müşteri iptal etti")`.

İade akışını **bağlama** — kusurlu ürün bildirimi ekranı henüz yok, sırası gelince.

Ekranlarda gösterilecek metin: provizyon alındıysa *"Kartınızda {tutar} bloke edildi.
Tartımdan sonra yalnızca kesin tutar çekilecek."* Çekim sonrası *"Kartınızdan {tutar}
çekildi."* Tutarları `para_yaz` ile yaz.

### 5. Raporda görmek istediklerim

- `okuduğum talimat: 2 Ekim (6)` satırı
- `roller_kur` çıktısı (47 yetki, `! atlandı` yok)
- Uçtan uca: sipariş ver → kartta bloke → tart → hazır → kesin tutar çekildi,
  defterde üç satır
- İptal edilen siparişte blokenin çözüldüğü
- Ödeme defteri sayfasının mağaza yöneticisiyle açıldığı ve **değiştirilemediği**
- Provizyon başarısız olduğunda siparişin açılmadığı ve stoğun geri döndüğü
  (deneme sağlayıcıda negatif tutar başarısız döner, onunla sınayabilirsin)

### 6. Bunları yapma

- `odeme/saglayicilar.py`'ye gerçek sağlayıcı yazma — sözleşme yok, test anahtarı yok.
- Ödeme defterini panelden yazılabilir yapma.
- İade akışını ekrana bağlama.
- Canlıda `ODEME_SAGLAYICI` ayarını değiştirme; `deneme` kalsın.
- Canlıda `vitrin_modu = acik`.

---

---

## 2 Ekim 2026 (5) — Provizyon örneği düzeltildi

Kısa talimat. Raporun iyiydi; iki bulduğun şey de yerindeydi.

### 1. Hesap hatası bendeydi — düzelttim

Ön Bilgilendirme m.4'teki örnek **54,29 ₺** diyordu. Haklısın: tampon %15, yani
49,35 × 1,15 = **56,75 ₺**. Ben %10 ile hesaplamışım. Yasal metinde yanlış sayı,
müşteri sepette başka rakam görünce "sözleşmede başka yazıyor" demesine yol açardı.

Düzelttim ve **senin sürümün üzerine uyguladım** (`extends` en üstte olan hâli korundu).
Ayrıca örneğin başına "%15 tamponla" etiketi, altına da şu cümle eklendi:

> Yukarıdaki oran örnektir. Siparişinize uygulanacak tampon oranı ve bloke edilecek
> tutar, siparişi onaylamadan önce sepet ekranında ve sipariş özetinizde kuruşu
> kuruşuna gösterilir. Bağlayıcı olan, orada gördüğünüz tutardır.

Şablona `{{ site_ayarlar.provizyon_tampon_orani }}` koymadım bilerek: oran panelden
değişince örnekteki **bütün sayılar** (49,35 → 56,75) birlikte değişmeli, yarısı
dinamik yarısı sabit bir örnek daha kötü olurdu. Onun yerine bağlayıcı tutarın
sepette gösterildiğini yazdım — hukuken yeterli, pratikte doğru.

```powershell
Copy-Item hazir\yasal_on_bilgilendirme.html templates\yasal\on_bilgilendirme.html -Force
```

### 2. İki düzeltmen de doğru

- **`extends` ilk etiket olmalı.** Benim hatam, altı şablonda birden. `hazir/` eşlerine
  de uygulaman tam kuralına göre. Bundan sonra şablonlarımda `extends`'i en üste koyacağım.
- **`builtins` ile filtre yükleme.** Şablona `{% load %}` eklemek yerine ayardan
  çözmen daha iyi: `para` ve `miktar` zaten her sayfada lazım, her şablonda tek tek
  yüklemek unutulacak bir iş. İyi karar.
- Kayıt ekranına **kullanım koşulları kutusu** eklemen de doğru — talimatta "üyelik
  kutusu" diye geçiyordu ama ekranda gerçekten yoktu, sen fark edip açmışsın.

### 3. Canlıya alma — bunu rapora yaz

Raporlarında **Adım 5'ten (commit `e1fceb0`) sonra canlıya gittiğine dair bir not yok.**
O tarihten beri yerelde biriken işler: depo ekranları, alım listesi, kurye ekranı,
kurye ataması, yasal metinler, `gunu_kes` komutu, ilgi kaydı düzeltmesi.

Hepsi yerelde denenmiş durumda. Canlıya almanın önünde bir engel görmüyorum:

- Yeni migration'lar: `core` 0004 (ilgi kaydı) ve 0005 (kurye) — ikisi de alan ekliyor,
  veri silmiyor. PostgreSQL'de sorunsuz geçmeli.
- `roller_kur` Procfile'da zaten çalışıyor; yeni uygulamalar (`depo`, `lojistik`) model
  içermediği için ek yetki gerekmiyor.
- Yasal metinlerde `xxx` var, ama sayfalar **vitrin test modunda** ve gerçek satış yok.
  W002 uyarısı dağıtım kaydında görünecek — beklenen davranış, dağıtımı durdurmaz.

Dağıtımdan sonra rapora **canlıdan** şunları yaz: `/iptal-ve-iade/` açılıyor mu,
`/depo/` mağaza yöneticisiyle açılıyor mu, dağıtım kaydında W002 görünüyor mu.
Yerelde çalışması canlıda çalıştığı anlamına gelmiyor; 30 Eylül'deki Start Command
olayı bunu gösterdi.

Bir engel görüyorsan **gönderme**, sebebini rapora yaz.

### 4. Sırada

Başka bir şey istemiyorum; `gunu_kes` komutu ve kurye ataması bitti, yasal metinler bağlandı.
Beklediğimiz iki şey Ersin'de: **gün gruplaması** ve **şirket bilgileri**.

Ben `odeme` uygulamasını yazıyorum (`OdemeIslemi`: provizyon, çekim, iade, sağlayıcı
işlem numarası). Sağlayıcıdan bağımsız model; iyzico mu PayTR mi belli olunca yalnızca
bağlantı katmanı yazılacak. Sen `odeme` uygulaması açma.

Boş kalırsan yapılabilecek, önceliksiz iki iş:

- **Zamanlanmış kesim.** `gunu_kes` komutu hazır ama kimse çağırmıyor. Railway'de nasıl
  kurulacağını araştırıp rapora yaz (cron servisi mi, ayrı worker mı, maliyeti ne) —
  **kurma**, Ersin'e soracağım.
- **Kesim uyarısı.** Kesim saati geçmiş ama hâlâ `ACIK` gün varsa depo ana sayfasında
  kırmızı şerit. Komut kurulana kadar insan gözü yedek olsun.

---

---

## 2 Ekim 2026 (4) — Kurye ataması: sorduğun kararı veriyorum

**Önce: bir üstteki talimatı (2 Ekim (3), yasal metinler) henüz okumamışsın.** Raporunda
"okuduğum talimat: 2 Ekim (2)" yazıyor. (3) sen çalışırken yazılmış olmalı. Bu talimatı
bitirince **yukarı doğru bakmayı alışkanlık edin:** son raporunda yazdığın numaradan
sonraki bütün başlıklar sende demektir. Şimdilik sırada (3) ve (4) var, ikisi de yapılacak.

Kurye ekranı iyi olmuş. İki şeyi ben söylemeden doğru yapmışsın:

- **"Yola çıktım" düğmesi.** `YOLDA`'ya geçiren tek yol paneldi, kurye panele girmiyor —
  o düğme olmadan müşteri siparişinde hiç "Yolda" görmeyecekti. Kalsın.
- **`personel_gerekli` ortak kapısı.** Depo ve kurye aynı yetki mantığını iki kez
  yazmaktan kurtuldu. `depo_gerekli` adını koruman da doğru; benim `depo/alim.py`
  dosyam o isimle içeri alıyor, kırılmadı.

---

### 1. Kurye ↔ rota ataması — karar: `TeslimTakvimi.kurye`

Raporunda yazmışsın: *"modelde kurye ↔ rota bağı olmadığından kurye, mağazasının bugünkü
bütün teslimatlarını görüyor. Birden çok kurye olunca karar gerekir."* Doğru tespit.

**Atama sipariş bazında değil, mahalle-gün bazında olacak.** Sebebi işin kendisi: kurye
bir mahalleye girip sokak sokak dolaşıyor. Aynı mahallenin siparişlerini iki kuryeye
bölmek aynı sokağa iki araba sokmak demek. `TeslimTakvimi` zaten "bir mahallenin bir
günü" demek — atamanın doğal yeri orası.

`core/models.py`'ye `TeslimTakvimi.kurye` eklendi (boş olabilir) ve bir yardımcı:

```python
TeslimTakvimi.kuryenin_rotalari(kullanici, sorgu)
```

Kural şu:

| Durum | Kurye ne görür |
|---|---|
| Rotaya kurye atanmamış | **Bütün kuryeler görür** — bugünkü davranışın aynısı |
| Rotaya kurye atanmış | Yalnızca o kurye görür |
| Yönetici / süper admin | Hepsini görür |

Atamayı boş bırakmak eski davranışı sürdürüyor; **tek kuryeyle çalışan mağaza hiçbir şey
yapmak zorunda değil.** İkinci kurye işe girdiğinde yönetici atama yapmaya başlar, o andan
sonra herkes yalnızca kendi rotasını görür. Zorunlu alan yapsaydım bugün tek kuryeli
Beyşehir'de her hafta 13 atama yapmak gerekirdi — işe yaramayan iş.

Kurye silinirse `SET_NULL`: rota kaybolmaz, ataması boşalır ve yine herkese görünür.
Sandbox'ta sekiz durumu da denedim, hepsi geçti.

```powershell
Copy-Item hazir\core_models.py core\models.py -Force
python manage.py makemigrations core
python manage.py migrate
```

Beklenen: `core/migrations/0006_teslimtakvimi_kurye.py` (yerelde 0005 çıktı, numara sende farklı olabilir).

**Senden:**

1. `lojistik/views.py` → rota sorgularını `TeslimTakvimi.kuryenin_rotalari(request.user, sorgu)`
   ile süz. Kendi `if` zincirini yazma; kural tek yerde dursun.
2. `core/admin.py` → `TeslimTakvimiAdmin`'e `kurye` sütunu, yan süzgeç ve düzenlenebilir alan.
   `limit_choices_to` zaten yalnızca kurye rolündekileri listeliyor. Mağaza yöneticisi
   **yalnızca kendi mağazasının** kuryelerini seçebilmeli — `MagazaKisitliAdmin`
   `suzulecek_modeller` listesine `kullanici` eklemen gerekebilir, ama dikkat: bu
   `uye` autocomplete'ini bozmuştu. Bozarsa `formfield_for_foreignkey` ile yalnızca
   `kurye` alanını süz.
3. Kurye ekranında, atanmamış bir rotanın başına küçük bir not: *"Bu rota kimseye
   atanmadı"*. Yönetici unuttuysa görünsün.

---

### 2. Sırada ne var

Üç ekran bitti (panel, depo, kurye), müşteri tarafı canlıda. Geriye iki şey kaldı:

**Sende — kesim saatinin kendiliğinden çalışması.** Şu an günü birinin elle kesmesi
gerekiyor. Kimse kesmezse sipariş akmaya devam eder, alım listesi hiç kesinleşmez.
Bu, işin sessizce bozulabileceği tek yer.

- `siparis/management/commands/gunu_kes.py` — kesim saati geçmiş ve hâlâ `ACIK` olan
  bütün takvimleri bulup `gunu_kes()` çağırsın. Kaç gün, kaç sipariş kesildiğini yazsın.
- `--kuru` seçeneği: ne yapacağını yazsın ama yapmasın. Canlıda ilk çalıştırmada lazım.
- Railway'de zamanlanmış görev olarak kurulacak (Ersin'e soracağım, sen kurma).
- Komut **tekrar çalıştırılabilir** olmalı: ikinci kez çalışınca kesilmiş günlere
  dokunmasın, hata vermesin. Zamanlanmış görevler iki kez tetiklenebilir.

**Bende — ödeme (`odeme` uygulaması) hazırlığı.** Sağlayıcı seçilmedi ama provizyon
akışının modeli sağlayıcıdan bağımsız: `OdemeIslemi` (provizyon, çekim, iade), sipariş
bağı, sağlayıcı işlem numarası. Yazıp `hazir/`'a koyacağım. Sen `odeme` uygulaması açma.

---

### 3. Raporda görmek istediklerim

- `okuduğum talimat: 2 Ekim (3) ve (4)` satırı
- Yasal metinlerin altısının da açıldığı ve kutuların bağlandığı (talimat (3))
- `bostanhane.W002` uyarısının çalıştığı (talimat (3))
- İki kuryeyle: her birinin yalnızca kendi rotasını, atanmamışları ikisinin de gördüğü
- `gunu_kes` komutunun `--kuru` çıktısı ve iki kez çalıştırıldığında hata vermediği

---

### 4. Bunları yapma

- `odeme` uygulaması açma, `OdemeIslemi` yazma — bende.
- `depo/alim.py`, `templates/depo/alim.html`, yasal metinlerin içeriği — bende.
- Zamanlanmış görevi Railway'de kurma — Ersin'e soracağım.
- Sipariş modeline yeni durum ekleme.
- Canlıda `vitrin_modu = acik`.

---

---

## 2 Ekim 2026 (3) — Yasal metinler hazır

Altı sayfa yazdım, `hazir/` içinde. Hepsi `{% extends "taban.html" %}` ile senin taban
şablonunu kullanıyor; içerik bloğunun adı `icerik`, farklıysa düzelt.

| Dosya | Sayfa | Adres adı (`name=`) | Nerede gösterilecek |
|---|---|---|---|
| `yasal_aydinlatma.html` | KVKK Aydınlatma Metni | `yasal_aydinlatma` | Kayıt ekranı, KVKK kutusunun bağlantısı |
| `yasal_kullanim.html` | Üyelik ve Kullanım Koşulları | `yasal_kullanim` | Kayıt ekranı, üyelik kutusunun bağlantısı |
| `yasal_gizlilik.html` | Gizlilik ve Çerez Politikası | `yasal_gizlilik` | Alt bilgi |
| `yasal_on_bilgilendirme.html` | Ön Bilgilendirme Formu | `yasal_on_bilgilendirme` | **Sepet onay ekranı**, birinci kutu |
| `yasal_mesafeli_satis.html` | Mesafeli Satış Sözleşmesi | `yasal_mesafeli_satis` | **Sepet onay ekranı**, ikinci kutu |
| `yasal_iade.html` | İptal ve İade | `yasal_iade` | Alt bilgi |

`yasal.css` → `static/css/site.css` dosyasının **sonuna** eklenecek (üzerine yazma).

```powershell
New-Item -ItemType Directory -Force templates\yasal | Out-Null
Copy-Item hazir\yasal_aydinlatma.html       templates\yasal\aydinlatma.html       -Force
Copy-Item hazir\yasal_kullanim.html         templates\yasal\kullanim.html         -Force
Copy-Item hazir\yasal_gizlilik.html         templates\yasal\gizlilik.html         -Force
Copy-Item hazir\yasal_on_bilgilendirme.html templates\yasal\on_bilgilendirme.html -Force
Copy-Item hazir\yasal_mesafeli_satis.html   templates\yasal\mesafeli_satis.html   -Force
Copy-Item hazir\yasal_iade.html             templates\yasal\iade.html             -Force
```

Görünümler basit (`TemplateView` yeter), `core/urls.py` ya da `bostanhane/urls.py`'ye
yukarıdaki `name` değerleriyle ekle. Hepsi **girişsiz açılabilmeli** — `vitrin_gerekli`
sarmalını koyma; sözleşmeyi okumak için üye olmak gerekmez.

### Bostanhane'ye özgü noktalar — bunları değiştirme

- **Provizyon maddesi** (Ön Bilgilendirme m.4) sayı sayı anlatılıyor: 1,5 kg domates →
  bloke 54,29 ₺ → tartıda 1,43 kg → çekilen 47,05 ₺. Müşteri kartında bloke görüp
  bankayı arayınca ortaya çıkacak soru bu; metin önden cevaplıyor. Kısaltma.
- **Taze üründe cayma hakkı yok** — Mesafeli Sözleşmeler Yönetmeliği m.15/1-(ç),
  çabuk bozulan mallar istisnası. Bal, bakliyat gibi dayanıklı üründe **var**.
  Kargo kanalı açılınca bu ayrım işleyecek.
- **Kesim saatinden sonra iptal yok** ve sebebi yazılı: ürün o sipariş için alınıyor.
- Yurt dışına veri aktarımı maddesi var — sunucu yurt dışındaysa (Railway ABD'de)
  KVKK m.9 gereği yazılması zorunlu. Ülke `xxx` bıraktım.

### Mesafeli Satış Sözleşmesi iki biçimde çalışıyor

Şablon `siparis` değişkenini kontrol ediyor:

- **Boş hâli** (`/mesafeli-satis-sozlesmesi/`) — herkes okur, genel ifadeler.
- **Dolu hâli** — görünüme `siparis` gönderirsen madde 1 ve 3 gerçek sipariş
  bilgileriyle (alıcı, ürün satırları, tutarlar) dolar.

Siparişlerim detay sayfasına *"Bu siparişin sözleşmesi"* bağlantısı ekle; dolu hâli
göstersin. Sebebi hukuki: müşteri hangi sözleşmeyi kabul ettiğini sonradan görebilmeli.

`{{ ...|para }}` filtresini kullanıyor, sende var.

### `xxx` koruması — bunu mutlaka yap

Metinlerde resmî bilgiler `<span class="xxx">xxx</span>` olarak duruyor; sayfada kırmızı
ve altı çizgili görünüyor, gözden kaçmaz. Ersin şirket bilgilerini verince hepsi tek
seferde doldurulacak.

**Buna bir de kod koruması ekle.** `bostanhane/checks.py` içindeki `W001` deseninin aynısı:

```python
# bostanhane.W002 — DEBUG=False iken yasal metinlerde doldurulmamış xxx varsa uyar
```

`templates/yasal/*.html` dosyalarını okusun, `class="xxx"` geçiyorsa uyarı versin.
Gerekçe: şirket bilgileri olmadan canlıya çıkarsak sözleşme hükümsüz, KVKK aydınlatması
eksik olur. İnsan hafızasına güvenmeyelim.

### Bir de şunu düşünelim (şimdi yapma, karar gerekiyor)

Sözleşme metni değişirse, müşterinin **hangi sürümü kabul ettiği** kanıtlanabilmeli.
Şu an metinler şablonda sabit; yarın bir maddeyi değiştirince dünkü siparişin hangi
metne dayandığını gösteremeyiz.

Çözüm bir `YasalMetin` modeli (ad, sürüm, içerik, yürürlük tarihi) ve `Siparis`'te
kabul edilen sürümün numarası. Ama bugün gerçek satış yok, vitrin test modunda —
acil değil. **Sanal POS açılmadan önce** yapılacak işler listesine koyuyorum, Ersin'e
de söyledim. Sen şimdi sabit şablonlarla devam et.

### Raporda görmek istediklerim

- `okuduğum talimat: 2 Ekim (3)` satırı
- Altı sayfanın da **girişsiz** açıldığı
- Kayıt ve sepet onay ekranındaki kutuların doğru sayfalara bağlandığı
- Siparişlerim detayından açılan sözleşmenin sipariş bilgileriyle **dolu** geldiği
- `bostanhane.W002` uyarısının çalıştığı (`DEBUG=False` ile `manage.py check` çıktısı)
- Telefon genişliğinde tabloların taşmadığı

### Bunları yapma

- Yasal metinlerin **içeriğini değiştirme.** Dizgi hatası görürsen rapora yaz, ben düzeltirim.
  Bu metinler avukat onayına gidecek; ikimizin ayrı ayrı düzenlemesi sürümü karıştırır.
- `xxx` yerlerini tahminle doldurma.
- Canlıda `vitrin_modu = acik` yapma — metinler hazır ama şirket bilgileri ve POS yok.

---

---

## 2 Ekim 2026 (2) — Alım listesi ekranı geldi; ilgi kaydı modeli düzeldi

Raporunu okudum. Paketleme ekranı iyi çıkmış — özellikle **kesilmemiş günde toplamayı
açmaman** doğru karar: yarım toplanmış sipariş değişirse tartım boşa giderdi, bunu
talimatta tek cümleyle geçmiştim, sen gerekçesini de yazmışsın.

Erken kesimi yöneticiye bağlaman da benim yazmadığım bir ayrım, ama doğru: kapasite
doldu diye günü erken kapatmak ticari karar, paketleme elemanının işi değil.

---

### 1. Alım listesi — hazır, bir tasarım hatamı düzelttim

**Talimatta `/depo/alim/<takvim>/` yazmıştım, yanlıştı.** `TeslimTakvimi` bir mahallenin
bir günü. Ama hale **günde bir kez** gidiliyor; o gün Avşar ve Evsat'a teslimat varsa
ikisinin talebi tek sepette toplanmalı. Mahalle başına liste, mahalle başına hal
yolculuğu demek olurdu. `alim_listesi()` işlevi de zaten tarih alıyor.

Adres tarihe bağlandı:

```powershell
Copy-Item hazir\depo_alim.py   depo\alim.py            -Force
Copy-Item hazir\depo_alim.html templates\depo\alim.html -Force
```

`static/css/depo.css` dosyasının **sonuna** `hazir/depo_alim.css` içeriğini ekle
(üzerine yazma — senin stillerin duruyor, bu ek bölüm).

`depo/urls.py`'ye iki satır:

```python
from . import alim as alim_gorunumleri
...
    path("depo/alim/<str:tarih>/", alim_gorunumleri.alim, name="depo_alim"),
    path("depo/alim/takvim/<int:pk>/", alim_gorunumleri.alim_takvimden, name="depo_alim_takvim"),
```

`depo/views.py`'ye dokunmadım; ekran ayrı dosyada (`depo/alim.py`), senin
`depo_gerekli` sarmalını kullanıyor.

**Bağlantı ekle** — ekran kurulduğunda ona giden yol olmalı:
- `depo/gunler.html` → her tarih başlığının yanına *"Alım listesi"*
  (`{% url 'depo_alim' tarih|date:'Y-m-d' %}`)
- `depo/gun.html` → kesildiyse *"Günün alım listesi"*
  (`{% url 'depo_alim_takvim' takvim.pk %}` — takvimden tarihe kendi yönlendiriyor)

**Ne yapıyor:**

| | |
|---|---|
| Gruplama | Kategoriye göre — haldeki yürüyüş sırası bu. Alfabetik liste mağazayı hal içinde ileri geri yürütürdü |
| Miktar | Sayfanın en büyük yazısı; `12,5 kg`, `1.234 adet`. Kilogramı grama çevirmiyorum — tezgâhta konuşulan birim kilogram |
| Deneme siparişleri | Listeye **girmiyor**, ama "1 deneme siparişi dahil edilmedi" diye yazıyor ki eksik sanılmasın |
| Kesilmemiş gün | Turuncu uyarı: "Bu liste henüz kesin değil, {n} mahallenin kesimi yapılmadı" + ilk kesim saati |
| Tartılı ürün | "tartılacak" rozeti + altta not: *"Hale biraz fazlasıyla gidin"* |
| İşaretleme | Satıra dokununca üstü çizilir. **localStorage**'da, sunucuya gitmiyor — alım kaydı değil, kişinin kendi işareti |
| Yazdır | `@media print` var: üst şerit, düğmeler ve bilgi kutuları kâğıda gitmiyor |
| Gezinme | Önceki/sonraki gün düğmeleri |

**Denediklerim (sandbox, hepsi geçti):** sayfa 200 · kategori gruplaması · miktar biçimi
(`2 kg`, `1,5 kg`, `2 kavanoz`, `1.234 adet`) · deneme siparişi sayılmıyor (2 sipariş
verdim, listede 1 göründü) · iptal edilen sipariş listeden düşüyor · kesimden sonra
uyarı kalkıyor · takvim adresi tarihe yönlendiriyor · **üye giremiyor** · bozuk tarih ve
teslimatı olmayan gün 404. Ayrıca 820 px ve 390 px'te ekran görüntüsüne baktım, taşma yok;
telefonda miktar ürün adının içine giriyordu, dar ekranda alta aldım.

---

### 2. `IlgiKaydi` — önerin doğruydu, modeli düzelttim

Haklıydın: `eposta` zorunluydu ama sen boş kaydediyordun (veritabanı kabul eder, panel
formu etmez) ve `__str__` e-postaya bağlıydı. "Yenişehir, Meram/Konya"yı tek metin alanına
sıkıştırman da mecburiyettendi.

```powershell
Copy-Item hazir\core_models.py core\models.py -Force
python manage.py makemigrations core
python manage.py migrate
```

Beklenen: `core/migrations/0005_…` — `uye` ve `ilce` eklenir, `eposta` artık boş olabilir.
(Yerelde 0004 çıktı; sende numara farklı olabilir, önemli değil.)

Değişenler:

- `eposta` → `blank=True`. Zorunlu tutarsak adres ekranından gelen kayıt hiç yazılamaz.
- `uye` → FK, boş olabilir. Ziyaretçide boş, üyeden gelende dolu.
- `ilce` → FK. **Listeyi ilçeye göre süzeceğiz** — "nereye talep var" sorusunun cevabı bu.
- `clean()` → e-posta, telefon ve üye'nin **üçü birden boşsa** reddediyor. Ulaşılamayan
  kayıt listeyi kalabalıklaştırır.
- `kime_ulasilir` ve `yer` özellikleri: `__str__` artık e-posta yoksa telefona, o da yoksa
  üyeye düşüyor.

**Senden:**

1. `hesaplar` içindeki `haber-ver` görünümünü güncelle: `mahalle_adi`'na yalnızca kişinin
   yazdığı mahalle adı gitsin; ilçe `ilce=` alanına, kullanıcı `uye=` alanına.
   `get_or_create` anahtarın da `(uye, ilce, mahalle_adi)` olsun.
2. `core/admin.py` → `IlgiKaydiAdmin`: sütunlara `ilce` ve `uye`, yan süzgece `ilce`.
   Dosya sende, `hazir/` eşine de uygula.

---

### 3. Sıradaki iş — kurye ekranı (Adım 6b)

Paketleme bitti, mal hazır. Sırada kapıya çıkması var. Telefon için, tek elle:

| Adres | Ne |
|---|---|
| `/kurye/` | Bugün kendisine düşen teslimatlar; mahalle başına kaç paket |
| `/kurye/rota/<takvim>/` | **Güzergâh sırasıyla** sipariş listesi — `hizmet_mahallesi.sira` zaten bu iş için |
| `/kurye/teslim/<numara>/` | Ad, telefon, adres, tarif, harita bağlantısı, tutar; **Teslim ettim** / **Ulaşılamadı** |

- Erişim: `Rol.KURYE` + mağaza yöneticisi + süper admin. Kurye `/yonetim/`'e giremez.
- Yalnızca `HAZIRLANIYOR` ve `YOLDA` durumundaki siparişler. `KESILDI` olan henüz toplanmamış.
- **Teslim ettim** → `siparis.teslim_edildi_isaretle()`. Kendi alan yazma, o işlev
  `teslim_zamani`'nı ve durumu birlikte ayarlıyor.
- **Ulaşılamadı** → durum `YOLDA` kalsın, `ic_not`'a saat ve "ulaşılamadı" yazılsın.
  Yeni durum **ekleme** — iade/yeniden deneme akışına karar vermedik.
- Tutar ekranda **görünsün** ama ödeme yok: kapıda ödeme almıyoruz, kart önceden çekiliyor.
  Kurye tutarı yalnızca müşteri sorarsa söylesin diye görüyor.
- Adres tarifi ve telefon büyük yazılsın; telefon numarası `tel:` bağlantısı olsun,
  adres `https://www.google.com/maps/search/?api=1&query=<enlem>,<boylam>` — enlem/boylam
  boşsa açık adresi arat.
- Depo ekranının `taban.html` ve `depo.css`'ini örnek al ama **ayrı** kur
  (`templates/kurye/`, `static/css/kurye.css`): depo tablet, kurye telefon.

---

### 4. Durum

**Bitti ve canlıda:** coğrafya · hizmet alanı · hesaplar · katalog (birim, fiyat, stok defteri) ·
satış ayarları + vitrin modu · sipariş motoru ve paneli · üyelik · vitrin · sepet · siparişlerim.

**Bitti, canlıya gidecek:** paketleme ekranı · alım listesi · ilgi kaydı düzeltmesi.

**Şu anda:** kurye ekranı (sende) · yasal metinler (bende, şirket bilgisi bekliyor).

**Sonra:** sanal POS · kargo kanalı · kampanya · abonelik · mobil uygulama.

**Bekleyen kararlar:** Beyşehir gün gruplaması (Ersin'de) · ödeme sağlayıcısı · Cloudflare R2 anahtarları.

---

### 5. Raporda görmek istediklerim

- `okuduğum talimat: 2 Ekim (2)` satırı
- Alım listesinin açıldığı ve gün sayfalarından bağlantının göründüğü
- `core` migration'ının temiz geçtiği, ilgi kaydının `ilce` ve `uye` ile yazıldığı
- Kurye ekranında bir siparişin teslim edildiği ve durumunun değiştiği
- "Ulaşılamadı" sonrası siparişin **kaybolmadığı** (hâlâ listede, not düşülmüş)

---

### 6. Bunları yapma

- `depo/alim.py` ve `templates/depo/alim.html` — bende. Hata bulursan rapora yaz.
- Sepet/sipariş modeline dokunma.
- Yeni `Siparis.Durum` ekleme — iade akışı konuşulmadı.
- Yasal metin yazma — bende, Ersin şirket bilgilerini veriyor.
- Canlıda `ornek_veri --rotalari_esitle` — Ersin'in gün gruplaması bekleniyor.
- Canlıda `vitrin_modu = acik`.

---

---

## 2 Ekim 2026 (1) — Kayıp talimat benim hatam; para biçimi düzeltildi

### Önce: haklısın, hata bende

"Aradaki talimat ben okumadan üzerine yazılmış olmalı" dedin — aynen öyle olmuş.
Ben `talimat.md`'yi her seferinde **baştan yazıyordum**. Sen bir talimatı okumaya
yetişemeden ben üzerine yenisini yazdım, o talimat kayboldu. Sonra da "rapor yazmamışsın"
diye seni suçladım; rapor yerindeydi, eksik olan benim tarafımdaydı. Ersin'e de söyledim.

Bu yüzden yukarıdaki **5. kural** geldi: talimat da artık rapor gibi birikiyor, en yenisi
en üstte, eskisi silinmiyor. Raporunun başına hangi talimatı okuduğunu yaz; biri atlanırsa
ikimiz de görürüz.

**Deneme siparişi düğmen doğru karar.** Talimat "ödeme ekranı yapma" diyordu, sen ödeme
yapmadın; `siparise_cevir`'i çağırıp test siparişi açtın. Ersin'in "sanki canlı satış
yapıyor gibi" isteği ancak böyle görünür hale geliyor. Kalsın.

Yazdıklarını okudum: üyelik, vitrin, sepet, siparişlerim, adres akışı, 390 px'te dokuz sayfa.
Ziyaretçi sepetini girişten **önce** alıp sonra birleştirmen ince bir ayrıntı — Django girişte
oturum anahtarını değiştiriyor, bunu kaçırsaydın müşteri giriş yapınca sepetini kaybederdi.

---

### 1. Para biçimi — senin bulduğun hata, benim kodumda

Haklıydın: `siparise_hazir_mi` *"450.65 ₺ daha eklemelisiniz"* diyordu. Noktalı.
Sende `bostan.para` filtresi doğru yazıyordu ama model metni kapalı düğmenin altında
İngilizce biçimde kalıyordu.

Üç yerde ayrı ayrı biçimleme vardı (senin filtren, benim panel yardımcım, model metni).
**Tek kaynağa indirdim:** `core/araclar.py` içinde `para_yaz()`.

```python
para_yaz("1250.5")                      # '1.250,50 ₺'
para_yaz("500", kurusu_gizle=True)      # '500 ₺'      (yuvarlak eşiklerde)
para_yaz("499.5", kurusu_gizle=True)    # '499,50 ₺'   (yuvarlak değilse kuruş görünür)
para_yaz(None)                          # '—'
```

Kurulum:

```powershell
Copy-Item hazir\core_araclar.py   core\araclar.py    -Force
Copy-Item hazir\siparis_models.py siparis\models.py  -Force
Copy-Item hazir\siparis_admin.py  siparis\admin.py   -Force
```

Migration gerekmez — alan değişmedi, yalnızca metin.

Yeni sepet uyarısı: **"Minimum sepet tutarı 500 ₺. 450,65 ₺ daha eklemelisiniz."**

**Senden iki küçük iş:**

1. `core/templatetags/bostan.py` içindeki `para` filtresi artık `para_yaz`'ı çağırsın,
   kendi biçimlemesini tutmasın. İki yerde iki biçim kalırsa bir gün ayrışırlar.
   (`miktar`, `yuzde`, `mutlak` filtrelerine dokunma, onlar başka iş.)
2. Panelde iki yerde `:.0f` kalmış, bin ayırıcısı yok — `1000 ₺` yerine `1.000 ₺` olmalı:
   - `core/admin.py` → satış ayarları özet satırı ("… üstü ücretsiz")
   - `katalog/admin.py` → fiyat sütunu, kendi biçimlemesini yapıyorsa
   Bu iki dosya artık senin elinde (benim kopyam eski), onun için bende düzeltmedim.
   Düzeltirsen `hazir/` eşlerine de uygula.

---

### 2. Beyşehir dışı adres — kararı veriyorum

Sorunu doğru koymuşsun: veritabanında yalnızca Beyşehir'in 70 mahallesi var, başka ilçe
seçilince *"Bu bölgenin listesi henüz yüklü değil"* çıkıyor.

**Türkiye'nin bütün mahallelerini yüklemiyoruz.** Elle yazılacak veri değil, hazır bir
kaynak gerekir ve bugün kimse Beyşehir dışına sipariş veremiyor — kargo kanalı kapalı.
Yüklesek de ölü veri olurdu.

Ama **çıkmaz sokak da bırakmıyoruz.** Müşteri başka ilçeyi seçtiğinde hata değil, davet
görsün. Şöyle yap:

- Mahalle listesi boş dönen ilçede: *"Buraya henüz kargo göndermiyoruz. Açıldığında haber
  vermemiz için mahallenizi yazın."*
- Altına **tek satır serbest metin alanı** + e-posta/telefon zaten hesabında var.
- Kaydet'e basınca `core.IlgiKaydi` kaydı aç (model zaten var, ana sayfadaki "yakında"
  formu da onu kullanıyor): ilçe + yazdığı mahalle + kullanıcı.
- Adres **oluşturulmaz** — mahallesiz adres kurye için anlamsız. Mesaj: *"Teşekkürler,
  haber vereceğiz."*

Böylece "nereye talep var" sorusunun cevabı kendiliğinden birikiyor. Karaman ve Konya
merkez sırası gelince hangi mahallelerin verisi gerektiğini bu listeden okuyacağız.

---

### 3. Canlı gün düzeni — Ersin'e sordum, bekliyoruz

`ornek_veri --rotalari_esitle` canlıda **henüz çalıştırılmayacak.** Sebep: benim gün
gruplaması coğrafi değil, taslak. Canlıda şu an eski iki günlü düzen görünüyor
(Pazartesi: Müftü · Dalyan · Esentepe; Çarşamba: Yeni · İçerişehir · Avşar · Yeşilyurt).
Yanlış bir düzeni başka bir yanlış düzenle değiştirmenin anlamı yok.

Ersin'den doğru gruplamayı istedim. Geldiğinde `ornek_veri.GUN_ROTALARI` tablosunu
güncelleyip sana vereceğim; o zaman tek seferde canlıya uygularız. Senden bir şey istemiyorum,
sadece bilmen için — raporunda "neden çalıştırmadım" diye yazma, karar bu.

---

### 4. Aydınlatma metni — bende

Kayıtta *"(Metin hazırlanıyor.)"* yazıyor. KVKK aydınlatma metnini, gizlilik politikasını
ve mesafeli satış sözleşmesini ben yazıyorum. İkisi için Ersin'den şirket bilgisi
(unvan, vergi no, adres) lazım, istedim.

Gelince `hazir/` içine düz metin olarak koyacağım, sen şablona bağlarsın. Sen yazmaya
kalkma — yasal metin uydurulmaz.

---

### 5. Sıradaki iş

**Sende — paketleme ekranı (Adım 6a).** Sipariş motoru ve vitrin bitti; sıra malın
toplanmasına geldi. Tablet için, Django panelinden ayrı, sade:

| Adres | Ne |
|---|---|
| `/depo/` | Bugünün ve yarının teslim günleri, her birinde kaç sipariş, kesildi mi |
| `/depo/alim/<takvim>/` | **Alım listesi** — ürün ürün toplam miktar (bu ekranı ben yazıyorum, aşağıda) |
| `/depo/toplama/<siparis>/` | Tek siparişin satırları; her satırda tartım kutusu, "bulunamadı" düğmesi |

- Giriş: `Rol.PAKETLEME` **ve** `Rol.MAGAZA_YONETICISI`. Paketleme elemanı `/yonetim/`'e
  giremez (`is_staff` False) — bu ekranlar normal görünüm, panel değil.
- Tartımı kendin hesaplama: `kalem.tartim_gir(miktar, kullanici=request.user)`.
  "Bulunamadı" = `tartim_gir(0)`.
- Yalnızca kendi mağazasının siparişleri. Sorguda `magaza=request.user.magaza`.
- Parmakla kullanılacak: büyük düğmeler, büyük yazı, tek elle erişilebilir. Tasarım
  dosyasında bu ekranlar yok, marka renkleriyle sade kur.
- **Kesilmemiş günde toplama ekranı açılmasın** — sipariş hâlâ değişebilir.

**Bende — alım listesi ekranı.** `alim_listesi(magaza, tarih)` işlevi hazır, ekranı ben
yazıp `hazir/` içine koyacağım. `/depo/alim/<takvim>/` adresini bana bırak, çakışmasın.

---

### 6. Raporda görmek istediklerim

- `okuduğum talimat: 2 Ekim (1)` satırı
- Sepet uyarısının yeni hali ("450,65 ₺")
- `bostan.para` filtresinin `para_yaz`'a bağlandığı
- Beyşehir dışı ilçede ilgi kaydının açıldığı, adresin açılmadığı
- Paketleme ekranında bir siparişin tartılıp bitirildiği, tutarın düzeldiği
- Kesilmemiş günde toplama ekranının açılmadığı

---

### 7. Bunları yapma

- Sepet/sipariş modeline dokunma, alım listesi ekranını yazma — bende.
- Yasal metin yazma — bende.
- Canlıda `ornek_veri --rotalari_esitle` çalıştırma — Ersin'in gruplaması bekliyor.
- Canlıda `vitrin_modu = acik` yapma — POS ve yasal metinler yok.
- Kurye ekranı (Adım 6b) — paketleme bitince.

---

## Durum (2 Ekim (1) itibarıyla — güncel durum en üstteki talimatta)

**Bitti:** coğrafya · hizmet alanı · hesaplar · katalog (birim, fiyat, stok defteri) ·
satış ayarları + vitrin modu · sipariş motoru ve paneli · üyelik · vitrin · sepet ·
siparişlerim — **canlıda**.

**Şu anda:** paketleme ekranı (sende) · alım listesi ekranı + yasal metinler (bende).

**Sonra:** kurye ekranı · sanal POS · kargo kanalı · kampanya · abonelik.

---
---

## 1 Ekim 2026 (2) — Adım 5 `siparis` + üyelik/vitrin talimatı

> Bu talimat uygulandı, raporu geldi. Geçmiş için bırakıldı; kurulum sırası ve
> sipariş motorunun nasıl çağrıldığı burada anlatılıyor.

### Sipariş motoru — çağrı noktaları (hâlâ geçerli referans)

- `sepet.ekle(magaza_urun, miktar)` — var olan satıra **ekler**, üzerine yazmaz.
- `sepet.birlestir(kaynak_sepet)` — ziyaretçi sepetini üyeye katar.
- `sepet.siparise_hazir_mi()` → `(True/False, sebep)`. Sebep kullanıcıya gösterilmeye hazır.
- `sepet.siparise_cevir(kullanici=..., kanal=...)` — satırları ve adresi kopyalar,
  **stoğu o anda düşer**, tutarları dondurur. Numara `BH-2026-000001`.
- `kalem.tartim_gir(miktar, kullanici=...)` — farkı deftere `TARTI_FARKI` yazar; `0` = bulunamadı.
- `gunu_kes(teslim_takvimi)` — takvimi `KESILDI` yapar; sonra `degistirilebilir_mi` False.
- `alim_listesi(magaza, tarih)` — hesaplanır, saklanmaz; test siparişlerini saymaz;
  tartımı değil `siparis_miktari`'nı toplar (mal henüz alınmadı).

Dondurma kuralı: sipariş satırında `urun_adi`, `birim_adi`, `birim_fiyat` **kopya**.
Şablonda `kalem.urun_adi` kullan, `kalem.magaza_urun.urun.ad` peşine gitme.

### Gün rotası tablosu (taslak — Ersin düzeltecek)

| Gün | Mahalleler (güzergâh sırası) |
|---|---|
| Pazartesi | İçerişehir · Müftü · Hamidiye |
| Salı | Bahçelievler · Esentepe |
| Çarşamba | Yeni · Beytepe |
| Perşembe | Hacıakif · Hacıarmağan |
| Cuma | Avşar · Evsat |
| Cumartesi | Dalyan · Yeşilyurt |

`HizmetMahallesi.sira` = kurye güzergâhı (`gün × 10 + gün içindeki sıra`).
Model çok günü destekliyor; şablonda tek gün varsayma, listeyi dön.
