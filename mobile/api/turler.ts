// Sunucunun döndürdüğü biçimler (api/cikti.py). Para ve miktar metin olarak gelir.

export type Uye = {
  id: number;
  telefon: string;
  ad_soyad: string;
  eposta: string;
  rol: string;
  duyuru_izni: boolean;
  uye_tarihi: string;        // "2026-12-05"
  adresler?: Adres[];
};

export type GirisCevabi = { token: string; uye: Uye };

export type Teslimat = {
  takvim_id: number;
  mahalle: string;
  tarih: string;
  gun_adi: string;
  kesim_zamani: string;
  kalan_saniye: number;
};

export type Urun = {
  slug: string;
  ad: string;
  fiyat: string;
  birim: string;
  birim_kisa: string;
  tartili_mi: boolean;
  satis_adimi: string;
  baslangic_miktari: string;
  taze_mi: boolean;
  tazelik_metni: string;
  kargoya_uygun: boolean;
  stokta: boolean;
  etiket: string;
  gorsel: string | null;
  kategori: { ad: string; slug: string };
};

export type Vitrin = {
  kanal: 'yerel' | 'kargo';
  magaza: { ad: string; slug: string };
  adres_var: boolean;
  teslimat: Teslimat | null;
  deneme_modu: boolean;
  esikler: { minimum_sepet: string; teslimat_ucreti: string; ucretsiz_teslimat_esigi: string; provizyon_tampon_orani: string };
  kategoriler: { ad: string; slug: string; urun_sayisi: number }[];
  urunler: Urun[];
};

export type UrunDetay = Urun & {
  ambalaj_bilgisi: string;
  aciklama: string;
  uyari_metni: string;
  mevsim: string;
  durum_notu: string;
};

export type Adres = {
  id: number;
  baslik: string;
  mahalle: { id: number; ad: string };
  ilce: string;
  il: string;
  il_id: number;
  ilce_id: number;
  acik_adres: string;
  bina_no: string;
  kat: string;
  daire: string;
  tarif: string;
  varsayilan: boolean;
  yerel_teslimat_var: boolean;
  teslim_gunleri: string;
};

/** POST /adresler/ ve PATCH /adresler/<id>/ gövdesi (il, ilçe, mahalle numaraları). */
export type AdresGirdisi = {
  baslik: string;
  il: number;
  ilce: number;
  mahalle: number;
  acik_adres: string;
  bina_no: string;
  kat: string;
  daire: string;
  tarif: string;
};

export type AdresCevabi = { adres: Adres; mesaj: string };

export type SepetKalemi = {
  id: number;
  urun: { slug: string; ad: string; birim_kisa: string; tartili_mi: boolean; satis_adimi: string; gorsel: string | null };
  miktar: string;
  miktar_metni: string;
  birim_fiyat: string;
  tutar: string;
  provizyon_tutari: string;
  uygun: boolean;
};

export type Sepet = {
  kalemler: SepetKalemi[];
  ara_toplam: string;
  teslimat_ucreti: string;
  toplam: string;
  provizyon_tutari: string;
  tartili_var: boolean;
  eksik_tutar: string | null;
  ucretsize_kalan: string | null;
  adres: Adres | null;
  teslimat: Teslimat | null;
  secilebilir_gunler: Teslimat[];
  siparise_hazir: boolean;
  engel: string | null;
};

export type SiparisOzet = {
  numara: string;
  durum: string;
  durum_metni: string;
  kanal: string;
  olusturuldu: string;
  teslim_tarihi: string | null;
  toplam: string;
  kalem_sayisi: number;
  deneme: boolean;
};

export type SiparisKalemi = {
  id: number;
  urun_adi: string;
  birim: string;
  tartili_mi: boolean;
  birim_fiyat: string;
  siparis_miktari: string;
  teslim_miktari: string | null;
  tutar: string;
  bulunamadi: boolean;
  eksik: boolean;
  dusulen_tutar: string | null;
};

export type Siparis = SiparisOzet & {
  odeme_durumu_metni: string;
  teslimat: {
    ad_soyad: string; telefon: string; acik_adres: string; mahalle: string;
    ilce: string; il: string; tarif: string; takvim: Teslimat | null;
  };
  ara_toplam: string;
  teslimat_ucreti: string;
  provizyon_tutari: string;
  odeme: { bloke: string; cekilen: string; iade: string; acik_bloke: string; cozulen_fark: string };
  kalemler: SiparisKalemi[];
  adimlar: { ad: string; baslik: string; zaman: string | null; tamam: boolean }[];
  iptal_edilebilir: boolean;
  onay_bekliyor: boolean;
  otomatik_onaylandi: boolean;
  teslim_kodu: string | null;
  kodla_onaylandi: boolean;
  paketler: { muhur_no: string }[];
  uyari?: string | null;
};

export type Secenek = { id: number; ad: string };

export type Cografya = { iller?: Secenek[]; ilceler?: Secenek[]; mahalleler?: Secenek[] };

export type HizmetAlani = {
  kanal: 'yerel' | 'kargo';
  yerel_teslimat: boolean;
  mahalle: { id: number; ad: string; ilce: string; il: string };
  teslim_gunleri: string | null;
  siradaki_teslimat: Teslimat | null;
  kargo: { acik: boolean; not: string } | null;
};

export type KayitBilgisi = {
  telefon: string;
  ad_soyad: string;
  sifre: string;
  eposta: string;
  kvkk_onayi: boolean;
  kosullar_onayi: boolean;
  duyuru_izni: boolean;
};

export type MahalleTalebi = {
  il: number;
  ilce: number;
  mahalle: number | null;
  mahalle_adi: string;
  ad_soyad: string;
  telefon: string;
  eposta: string;
  kvkk_onayi: boolean;
};

export type MahalleTalebiCevabi = { sonuc: 'alindi' | 'zaten_var' | 'zaten_geliyoruz'; mesaj: string };

// -- kurye ----------------------------------------------------------------------
export type KuryeRotaOzet = {
  takvim_id: number;
  mahalle: string;
  tarih: string;
  sira: number;
  kurye: string | null;
  bekleyen: number | null;
  teslim_edilen: number | null;
  toplanmadi: number | null;
};

export type Durak = {
  numara: string;
  durum: string;
  durum_metni: string;
  ad_soyad: string;
  telefon: string;
  acik_adres: string;
  mahalle: string;
  ilce: string;
  tarif: string;
  harita: string;
  enlem: string | null;
  boylam: string | null;
  paket_sayisi: number | null;
  tutar: string;
  ulasilamadi: boolean;
  ulasilamadi_sayisi: number;
  teslim_tarihi: string | null;
  paketler: { muhur_no: string }[];
  eksik_kalemler: { urun_adi: string; bulunamadi: boolean }[];
  teslim_edilebilir?: boolean;
  kodla_onaylandi?: boolean;
};

export type KuryeBugun = {
  tarih: string;
  rotalar: KuryeRotaOzet[];
  dunden_kalanlar: Durak[];
  ulasilamadi_sebepleri: { anahtar: string; ad: string }[];
};

export type KuryeRota = KuryeRotaOzet & {
  sira_kaynagi: string;
  yola_cikacak: number;
  duraklar: Durak[];
};
