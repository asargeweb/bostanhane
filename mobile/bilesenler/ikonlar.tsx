// Basit çizgi ikonlar (react-native-svg). Emoji yok: her telefonda farklı görünür.

import Svg, { Circle, Path, Rect } from 'react-native-svg';

type Ozellik = { boyut?: number; renk?: string };

const cizgi = (renk: string) => ({
  stroke: renk, strokeWidth: 1.8, fill: 'none',
  strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const,
});

export function Ara({ boyut = 22, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Circle cx={11} cy={11} r={6.5} {...cizgi(renk)} />
      <Path d="M16 16l4.5 4.5" {...cizgi(renk)} />
    </Svg>
  );
}

export function Tezgah({ boyut = 24, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M3 9l1.5-5h15L21 9" {...cizgi(renk)} />
      <Path d="M3 9h18v1.5a3 3 0 01-6 0 3 3 0 01-6 0 3 3 0 01-6 0z" {...cizgi(renk)} />
      <Path d="M5 13.5V20h14v-6.5" {...cizgi(renk)} />
    </Svg>
  );
}

export function SepetIkon({ boyut = 24, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M4 9h16l-1.5 10.5h-13z" {...cizgi(renk)} />
      <Path d="M8.5 9l3.5-5 3.5 5" {...cizgi(renk)} />
    </Svg>
  );
}

export function Liste({ boyut = 24, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Rect x={5} y={3.5} width={14} height={17} rx={2} {...cizgi(renk)} />
      <Path d="M8.5 8.5h7M8.5 12h7M8.5 15.5h4" {...cizgi(renk)} />
    </Svg>
  );
}

export function Kisi({ boyut = 24, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Circle cx={12} cy={8.5} r={4} {...cizgi(renk)} />
      <Path d="M4.5 20.5c1.2-4 4-6 7.5-6s6.3 2 7.5 6" {...cizgi(renk)} />
    </Svg>
  );
}

// -- kategori ve ürün yer tutucuları ---------------------------------------------
export function Sut({ boyut = 28, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M9 2.5h6M9.5 2.5v3L7 9v12.5h10V9l-2.5-3.5v-3" {...cizgi(renk)} />
      <Path d="M7 13h10" {...cizgi(renk)} />
    </Svg>
  );
}

export function Yaprak({ boyut = 28, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M5 19C5 10 10 4.5 20 4c-.5 10-6 15-15 15z" {...cizgi(renk)} />
      <Path d="M5 19l8-8" {...cizgi(renk)} />
    </Svg>
  );
}

export function Kavanoz({ boyut = 28, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Rect x={7} y={3} width={10} height={3.5} rx={1} {...cizgi(renk)} />
      <Path d="M7.5 6.5C5.5 8 5 9.5 5 12v6.5A2.5 2.5 0 007.5 21h9a2.5 2.5 0 002.5-2.5V12c0-2.5-.5-4-2.5-5.5" {...cizgi(renk)} />
      <Path d="M5 13h14" {...cizgi(renk)} />
    </Svg>
  );
}

export function Findik({ boyut = 28, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M12 21c-4.5 0-7-3.5-7-7.5 0-3 1.5-5 3-6.5h8c1.5 1.5 3 3.5 3 6.5 0 4-2.5 7.5-7 7.5z" {...cizgi(renk)} />
      <Path d="M8 7c.5-2 2-3.5 4-3.5S15.5 5 16 7" {...cizgi(renk)} />
    </Svg>
  );
}

export function Kutu({ boyut = 28, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M3.5 7.5L12 3l8.5 4.5v9L12 21l-8.5-4.5z" {...cizgi(renk)} />
      <Path d="M3.5 7.5L12 12l8.5-4.5M12 12v9" {...cizgi(renk)} />
    </Svg>
  );
}

// -- ekran içi küçük ikonlar ------------------------------------------------------
export function Geri({ boyut = 24, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M15 5l-7 7 7 7" {...cizgi(renk)} />
    </Svg>
  );
}

export function Arti({ boyut = 20, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M12 5v14M5 12h14" {...cizgi(renk)} />
    </Svg>
  );
}

export function Eksi({ boyut = 20, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M5 12h14" {...cizgi(renk)} />
    </Svg>
  );
}

export function Cop({ boyut = 20, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13" {...cizgi(renk)} />
    </Svg>
  );
}

export function Tik({ boyut = 18, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M5 12.5l4.5 4.5L19 7.5" {...cizgi(renk)} />
    </Svg>
  );
}

export function Ileri({ boyut = 20, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M9 5l7 7-7 7" {...cizgi(renk)} />
    </Svg>
  );
}

// -- Hesabım satırları -----------------------------------------------------------
export function Konum({ boyut = 22, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M12 21s-6.5-6.2-6.5-11.2a6.5 6.5 0 0113 0C18.5 14.8 12 21 12 21z" {...cizgi(renk)} />
      <Circle cx={12} cy={9.8} r={2.4} {...cizgi(renk)} />
    </Svg>
  );
}

export function Kilit({ boyut = 22, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Rect x={5} y={10.5} width={14} height={10} rx={2} {...cizgi(renk)} />
      <Path d="M8 10.5V7.5a4 4 0 018 0v3" {...cizgi(renk)} />
    </Svg>
  );
}

export function Ev({ boyut = 22, renk = '#000' }: Ozellik) {
  return (
    <Svg width={boyut} height={boyut} viewBox="0 0 24 24">
      <Path d="M3.5 11L12 4l8.5 7" {...cizgi(renk)} />
      <Path d="M6 9.5V20h12V9.5M10 20v-5h4v5" {...cizgi(renk)} />
    </Svg>
  );
}
