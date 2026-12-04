// Marka değerlerinin tek kaynağı. Bileşenler renk ya da yazı tipi adını elle yazmaz, buradan alır.

export const renk = {
  bostan: '#1F5132',   // ana yeşil
  filiz:  '#79A548',
  harman: '#D98A2B',   // uyarı, kargo
  krem:   '#F6F3EA',   // zemin
  koyu:   '#16281C',   // metin
  gri:    '#5B675A',   // ikincil metin
  acikGri:'#8A968A',
  cizgi:  '#E3DDCD',
  yesilZemin: '#F2F7EF',
  sariZemin:  '#FDF3E6',
  beyaz: '#FFFFFF',
  hata: '#A3361F',
} as const;

// useFonts'ta yüklenen adlar (app/_layout.tsx). Başlık Fraunces 600, gövde Karla.
export const yazi = {
  baslik: 'Fraunces_600SemiBold',
  govde: 'Karla_400Regular',
  govdeKalin: 'Karla_700Bold',
} as const;

export const kose = { kart: 14, hap: 999 } as const;

// Dokunulabilir her şey en az bu kadar (parmak ucu).
export const DOKUNMA = 44;
