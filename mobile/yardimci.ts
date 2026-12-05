// Biçimleme tek yerde: bileşenlerin içinde para ya da süre biçimlenmez.

/** Sunucudan "1250.50" gibi ham metin gelir → "1.250,50 ₺". */
export function paraYaz(tutar: string | number | null | undefined): string {
  const sayi = typeof tutar === 'number' ? tutar : Number(tutar ?? 0);
  if (!Number.isFinite(sayi)) return '—';
  const [tam, kurus] = Math.abs(sayi).toFixed(2).split('.');
  const binli = tam.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  return `${sayi < 0 ? '-' : ''}${binli},${kurus} ₺`;
}

/** Kesime kalan süre: "2 gün 5 sa", "5 sa 12 dk", "12 dk". */
export function sureYaz(saniye: number): string {
  if (saniye <= 0) return 'kesim geçti';
  const gun = Math.floor(saniye / 86400);
  const sa = Math.floor((saniye % 86400) / 3600);
  const dk = Math.floor((saniye % 3600) / 60);
  if (gun > 0) return `${gun} gün ${sa} sa`;
  if (sa > 0) return `${sa} sa ${dk} dk`;
  return `${Math.max(dk, 1)} dk`;
}

const AYLAR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz',
  'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];

/** "2026-12-09" + "Çarşamba" → "9 Aralık Çarşamba". Saat dilimine takılmasın diye elle ayrıştırılıyor. */
export function tarihYaz(isoTarih: string, gunAdi?: string): string {
  const [, ay, gun] = isoTarih.split('-').map(Number);
  return `${gun} ${AYLAR[ay - 1]}${gunAdi ? ' ' + gunAdi : ''}`;
}

/** Türkçe büyük harf (i → İ). */
export function buyukHarf(metin: string): string {
  return metin.toLocaleUpperCase('tr-TR');
}

/** Sunucunun "1.500" gibi miktar metnini sayıya çevirir. */
export function sayi(metin: string | null | undefined): number {
  const n = Number(metin ?? 0);
  return Number.isFinite(n) ? n : 0;
}

/** Sunucuya giden miktar: üç hane, nokta ile ("1.500"). Kayan nokta artığı temizlenir. */
export function miktarGonder(n: number): string {
  return n.toFixed(3);
}

/**
 * Miktar yazımı: tartılı kilogramda 1'in altı gram ("500 g"), üstü virgüllü ("1,5 kg");
 * adetli üründe tam sayı ("3 adet").
 */
export function miktarYaz(n: number, birimKisa: string, tartili: boolean): string {
  const birim = birimKisa || '';
  if (tartili && birim.toLowerCase() === 'kg' && n < 1) return `${Math.round(n * 1000)} g`;
  const yuvarlak = Math.round(n * 1000) / 1000;
  const metin = Number.isInteger(yuvarlak) ? String(yuvarlak) : String(yuvarlak).replace('.', ',');
  return `${metin} ${birim}`.trim();
}

/** "5321112233" → "0532 111 22 33". */
export function telefonYaz(telefon: string): string {
  const t = (telefon || '').replace(/\D/g, '');
  if (t.length !== 10) return telefon;
  return `0${t.slice(0, 3)} ${t.slice(3, 6)} ${t.slice(6, 8)} ${t.slice(8)}`;
}
