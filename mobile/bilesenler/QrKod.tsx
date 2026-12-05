// Teslim kodunu QR olarak çizer. Kodlama `qrcode` paketinden (yalnız matris), çizim react-native-svg ile:
// ayrı bir QR bileşeni paketi kurmadık, çizim zaten elimizde.

import { useMemo } from 'react';
import Svg, { Path, Rect } from 'react-native-svg';
import QRCode from 'qrcode';

export default function QrKod({ deger, boyut = 200, renk = '#16281C' }: { deger: string; boyut?: number; renk?: string }) {
  const { yol, kenar } = useMemo(() => {
    const qr = QRCode.create(deger, { errorCorrectionLevel: 'M' });
    const n = qr.modules.size;
    let d = '';
    for (let y = 0; y < n; y++) {
      for (let x = 0; x < n; x++) {
        if (qr.modules.get(y, x)) d += `M${x} ${y}h1v1h-1z`;
      }
    }
    return { yol: d, kenar: n };
  }, [deger]);
  const bosluk = 4; // okuyucuların istediği sessiz kenar
  const tum = kenar + bosluk * 2;
  return (
    <Svg width={boyut} height={boyut} viewBox={`${-bosluk} ${-bosluk} ${tum} ${tum}`}>
      <Rect x={-bosluk} y={-bosluk} width={tum} height={tum} fill="#FFFFFF" />
      <Path d={yol} fill={renk} />
    </Svg>
  );
}
