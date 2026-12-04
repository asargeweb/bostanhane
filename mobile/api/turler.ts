// Sunucunun döndürdüğü biçimler (api/cikti.py). Para ve miktar metin olarak gelir.

export type Uye = {
  id: number;
  telefon: string;
  ad_soyad: string;
  eposta: string;
  rol: string;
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
  kategoriler: { ad: string; slug: string; urun_sayisi: number }[];
  urunler: Urun[];
};

export type Sepet = {
  kalemler: { id: number }[];
  ara_toplam: string;
  toplam: string;
};
