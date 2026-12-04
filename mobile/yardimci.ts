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
