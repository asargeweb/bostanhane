// Sunucuyla konuşan tek yer. Token telefonun şifreli kasasında (expo-secure-store) durur;
// AsyncStorage şifresiz olduğu için kullanılmıyor.

import * as SecureStore from 'expo-secure-store';
import type {
  Adres, AdresCevabi, AdresGirdisi, Cografya, Durak, KuryeBugun, KuryeRota, GirisCevabi, HizmetAlani, KayitBilgisi, MahalleTalebi, MahalleTalebiCevabi, Uye, Sepet, Siparis, SiparisOzet, UrunDetay, Vitrin,
} from './turler';

// www. ile: çıplak alan adı yönlendirmesi yolu atıyor (/api/v1/... ana sayfaya düşüyor).
const VARSAYILAN = 'https://www.bostanhane.com/api/v1/';
const TEMEL = (process.env.EXPO_PUBLIC_API_URL || VARSAYILAN).replace(/\/?$/, '/');
// Sitedeki sayfalar (yalnızca yasal metinler) API adresinden türetilir.
export const SITE = TEMEL.replace(/api\/v1\/$/, '');
const TOKEN_ANAHTARI = 'bostanhane_token';

export class ApiHatasi extends Error {
  durum: number;
  alanlar: Record<string, string[]>;
  constructor(mesaj: string, durum: number, alanlar: Record<string, string[]> = {}) {
    super(mesaj);
    this.durum = durum;
    this.alanlar = alanlar;
  }
}

// 401 gelince ne olacağına ekran katmanı karar verir (oturum.tsx girişe yollar).
let oturumDustu: (() => void) | null = null;
export function oturumDusunce(isle: (() => void) | null) {
  oturumDustu = isle;
}

export const tokenOku = () => SecureStore.getItemAsync(TOKEN_ANAHTARI);
export const tokenYaz = (t: string) => SecureStore.setItemAsync(TOKEN_ANAHTARI, t);
export const tokenSil = () => SecureStore.deleteItemAsync(TOKEN_ANAHTARI);

// Rol telefonda da tutulur: uygulama açılırken (ağ yokken bile) kurye mi müşteri mi, hangi yığın
// açılacağı bilinsin. Yetki sunucuda; bu yalnızca hangi ekranın gösterileceği.
const ROL_ANAHTARI = 'bostanhane_rol';
export const rolOku = () => SecureStore.getItemAsync(ROL_ANAHTARI);
export const rolYaz = (r: string) => SecureStore.setItemAsync(ROL_ANAHTARI, r);
export const rolSil = () => SecureStore.deleteItemAsync(ROL_ANAHTARI);

// Kayıtta seçilen mahalle: ilk adres formu onunla açılsın (sunucuya kayıtla gitmiyor).
// Adres kaydedilince ya da çıkışta silinir.
const KAYIT_MAHALLESI = 'bostanhane_kayit_mahallesi';
export const kayitMahallesiYaz = (veri: unknown) => SecureStore.setItemAsync(KAYIT_MAHALLESI, JSON.stringify(veri));
export const kayitMahallesiSil = () => SecureStore.deleteItemAsync(KAYIT_MAHALLESI);
export async function kayitMahallesiOku<T>(): Promise<T | null> {
  const metin = await SecureStore.getItemAsync(KAYIT_MAHALLESI);
  try {
    return metin ? (JSON.parse(metin) as T) : null;
  } catch {
    return null;
  }
}

async function istek<T>(yol: string, secenek: { yontem?: string; govde?: unknown } = {}): Promise<T> {
  const token = await tokenOku();
  const basliklar: Record<string, string> = { Accept: 'application/json' };
  if (secenek.govde !== undefined) basliklar['Content-Type'] = 'application/json';
  if (token) basliklar.Authorization = `Token ${token}`;

  let cevap: Response;
  try {
    cevap = await fetch(TEMEL + yol, {
      method: secenek.yontem ?? 'GET',
      headers: basliklar,
      body: secenek.govde === undefined ? undefined : JSON.stringify(secenek.govde),
    });
  } catch {
    throw new ApiHatasi('Sunucuya ulaşılamadı. İnternet bağlantınızı kontrol edin.', 0);
  }

  if (cevap.status === 204) return undefined as T;
  const veri = await cevap.json().catch(() => null);

  if (cevap.status === 401 && token) {
    await tokenSil();
    await rolSil();
    oturumDustu?.();
  }
  if (!cevap.ok) {
    // Sunucunun Türkçe cümlesi olduğu gibi gösterilir; o cümleler müşteriye göre yazıldı.
    const mesaj = veri?.hata ?? veri?.detail ?? `Beklenmeyen bir sorun oldu (${cevap.status}).`;
    throw new ApiHatasi(mesaj, cevap.status, veri?.alanlar ?? {});
  }
  return veri as T;
}

export const api = {
  giris: (telefon: string, sifre: string) =>
    istek<GirisCevabi>('giris/', { yontem: 'POST', govde: { telefon, sifre } }),
  cikis: () => istek<void>('cikis/', { yontem: 'POST' }),
  hesapSil: (sifre: string) => istek<{ mesaj: string }>('hesap-sil/', { yontem: 'POST', govde: { sifre } }),
  kayit: (bilgi: KayitBilgisi) => istek<GirisCevabi>('kayit/', { yontem: 'POST', govde: bilgi }),
  cografya: (secim: { il?: number; ilce?: number } = {}) =>
    istek<Cografya>(`cografya/${secim.ilce ? `?ilce=${secim.ilce}` : secim.il ? `?il=${secim.il}` : ''}`),
  hizmetAlani: (mahalle: number) => istek<HizmetAlani>(`hizmet-alani/?mahalle=${mahalle}`),
  mahalleTalebi: (talep: MahalleTalebi) =>
    istek<MahalleTalebiCevabi>('mahalle-talebi/', { yontem: 'POST', govde: talep }),
  ben: () => istek<Uye>('ben/'),
  benGuncelle: (bilgi: { ad_soyad?: string; eposta?: string }) =>
    istek<Uye>('ben/', { yontem: 'PATCH', govde: bilgi }),
  sifreDegistir: (eski_sifre: string, yeni_sifre: string) =>
    istek<{ mesaj: string; token?: string }>('sifre/', { yontem: 'POST', govde: { eski_sifre, yeni_sifre } }),
  adresler: () => istek<{ adresler: Adres[] }>('adresler/'),
  adresEkle: (girdi: AdresGirdisi) => istek<AdresCevabi>('adresler/', { yontem: 'POST', govde: girdi }),
  adresGuncelle: (id: number, girdi: Partial<AdresGirdisi>) =>
    istek<AdresCevabi>(`adresler/${id}/`, { yontem: 'PATCH', govde: girdi }),
  adresSil: (id: number) => istek<void>(`adresler/${id}/`, { yontem: 'DELETE' }),
  adresVarsayilan: (id: number) => istek<{ adres: Adres }>(`adresler/${id}/varsayilan/`, { yontem: 'POST' }),
  vitrin: () => istek<Vitrin>('vitrin/'),
  sepet: () => istek<Sepet>('sepet/'),
  urun: (slug: string) => istek<UrunDetay>(`urunler/${encodeURIComponent(slug)}/`),
  sepeteEkle: (urun_slug: string, miktar: string) =>
    istek<Sepet>('sepet/kalemler/', { yontem: 'POST', govde: { urun_slug, miktar } }),
  kalemMiktar: (id: number, miktar: string) =>
    istek<Sepet>(`sepet/kalemler/${id}/`, { yontem: 'PATCH', govde: { miktar } }),
  kalemSil: (id: number) => istek<Sepet>(`sepet/kalemler/${id}/`, { yontem: 'DELETE' }),
  teslimatSec: (secim: { adres_id?: number; teslim_takvimi_id?: number }) =>
    istek<Sepet>('sepet/', { yontem: 'PATCH', govde: secim }),
  siparisVer: () => istek<Siparis>('siparisler/', {
    yontem: 'POST', govde: { on_bilgilendirme: true, mesafeli_satis: true },
  }),
  siparisler: () => istek<SiparisOzet[]>('siparisler/'),
  siparis: (numara: string) => istek<Siparis>(`siparisler/${encodeURIComponent(numara)}/`),
  siparisIptal: (numara: string) =>
    istek<Siparis>(`siparisler/${encodeURIComponent(numara)}/iptal/`, { yontem: 'POST' }),
  // Kurye (rol: kurye). Sıra sunucuda (lojistik/islemler.duraklari_sirala): web ile aynı.
  kuryeBugun: () => istek<KuryeBugun>('kurye/bugun/'),
  kuryeRota: (takvimId: number) => istek<KuryeRota>(`kurye/rota/${takvimId}/`),
  kuryeYolaCik: (takvimId: number) =>
    istek<{ yola_cikan: number }>(`kurye/rota/${takvimId}/yola-cik/`, { yontem: 'POST' }),
  kuryeDurak: (numara: string) => istek<Durak>(`kurye/teslim/${encodeURIComponent(numara)}/`),
  kuryeTeslim: (numara: string, teslim_kodu?: string) =>
    istek<Durak>(`kurye/teslim/${encodeURIComponent(numara)}/`, {
      yontem: 'POST', govde: teslim_kodu ? { teslim_kodu } : {},
    }),
  kuryeUlasilamadi: (numara: string, sebep: string) =>
    istek<Durak>(`kurye/teslim/${encodeURIComponent(numara)}/ulasilamadi/`, { yontem: 'POST', govde: { sebep } }),
  teslimOnayi: (numara: string) =>
    istek<Siparis>(`siparisler/${encodeURIComponent(numara)}/teslim-onayi/`, { yontem: 'POST' }),
};
