// Kurye ekranlarının ortak parçaları: durak kartı, rozetler, harita ve telefon açma.
// Kurye ayakta, tek elle, güneş altında: yazı büyük, düğmeler parmak boyu.

import { Linking, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { ApiHatasi } from '../api/istemci';
import type { Durak } from '../api/turler';
import { kose, renk, yazi } from '../tema';
import { telefonYaz } from '../yardimci';
import { Ileri } from './ikonlar';

export const hataMetni = (e: unknown) => (e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.');

/**
 * Telefonun kendi harita uygulaması (tarayıcı değil): Android'de `geo:`, iOS'ta Apple Haritalar.
 * Hedef sunucudan gelir (koordinat ya da açık adres; web kurye ekranıyla aynı kural).
 */
export const haritadaAc = (d: Durak) => {
  const hedef = encodeURIComponent(d.harita);
  return Linking.openURL(Platform.OS === 'ios' ? `maps://?daddr=${hedef}` : `geo:0,0?q=${hedef}`);
};

export const ara = (d: Durak) => Linking.openURL(`tel:+90${d.telefon}`);

export function DurumRozeti({ durak }: { durak: Durak }) {
  const ikinci = durak.ulasilamadi_sayisi > 0 && durak.durum !== 'teslim_edildi' && durak.durum !== 'teslim_edilemedi';
  const [zemin, yaziRengi] =
    durak.durum === 'teslim_edildi' ? ['#EEF2EC', renk.gri]
      : durak.durum === 'teslim_edilemedi' ? ['#FBEDEA', renk.hata]
        : durak.durum === 'yolda' ? [renk.sariZemin, '#8A5A12']
          : [renk.yesilZemin, renk.bostan];
  return (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 6 }}>
      <View style={[st.rozet, { backgroundColor: zemin }]}>
        <Text style={[st.rozetYazi, { color: yaziRengi }]}>
          {durak.durum === 'hazirlaniyor' ? 'Paketlendi' : durak.durum_metni}
        </Text>
      </View>
      {ikinci ? (
        <View style={[st.rozet, { backgroundColor: renk.harman }]}>
          <Text style={[st.rozetYazi, { color: renk.beyaz }]}>2. deneme</Text>
        </View>
      ) : null}
    </View>
  );
}

export function DurakKarti({ durak, sira, altYazi, islemli }: {
  durak: Durak; sira?: number; altYazi?: string; islemli?: boolean;
}) {
  const bitti = durak.durum === 'teslim_edildi' || durak.durum === 'teslim_edilemedi';
  if (!islemli || bitti) return <DurakSatiri durak={durak} sira={sira} altYazi={altYazi} bitti={bitti} />;
  // Rotada her durağın altında harita ve telefon: kurye teslim ekranını açmadan yola koyulabilsin.
  return (
    <View style={{ marginBottom: 10 }}>
      <DurakSatiri durak={durak} sira={sira} altYazi={altYazi} bitti={bitti} birlesik />
      <View style={st.islemSatiri}>
        <Pressable style={st.islem} onPress={() => haritadaAc(durak)} accessibilityRole="button">
          <Text style={st.islemYazi}>🗺 Yol tarifi</Text>
        </Pressable>
        <View style={{ width: 1, backgroundColor: renk.cizgi }} />
        <Pressable style={st.islem} onPress={() => ara(durak)} accessibilityRole="button">
          <Text style={st.islemYazi}>📞 Ara</Text>
        </Pressable>
      </View>
    </View>
  );
}

function DurakSatiri({ durak, sira, altYazi, bitti, birlesik }: {
  durak: Durak; sira?: number; altYazi?: string; bitti: boolean; birlesik?: boolean;
}) {
  const router = useRouter();
  return (
    <Pressable
      style={[st.kart, bitti && { opacity: 0.55 }, durak.ulasilamadi && !bitti && st.uyari,
        birlesik && { marginBottom: 0, borderBottomLeftRadius: 0, borderBottomRightRadius: 0 }]}
      onPress={() => router.push({ pathname: '/kurye/teslim/[numara]', params: { numara: durak.numara } })}
      accessibilityRole="button"
    >
      {sira !== undefined ? <View style={st.sira}><Text style={st.siraYazi}>{sira}</Text></View> : null}
      <View style={{ flex: 1 }}>
        <Text style={st.ad}>{durak.ad_soyad}</Text>
        <Text style={st.alt} numberOfLines={2}>{altYazi ?? durak.acik_adres}</Text>
        <Text style={st.alt}>{telefonYaz(durak.telefon)}{durak.paketler.length ? ` · Mühür ${durak.paketler.map((p) => p.muhur_no).join(', ')}` : ''}</Text>
        <DurumRozeti durak={durak} />
      </View>
      <Ileri renk={renk.acikGri} />
    </Pressable>
  );
}

export const st = StyleSheet.create({
  kart: {
    flexDirection: 'row', alignItems: 'center', gap: 12, backgroundColor: renk.beyaz, borderWidth: 1,
    borderColor: renk.cizgi, borderRadius: 16, padding: 14, marginBottom: 10, minHeight: 76,
  },
  uyari: { borderColor: '#F0D9B6', backgroundColor: '#FFFBF4' },
  sira: { width: 36, height: 36, borderRadius: 18, backgroundColor: renk.bostan, alignItems: 'center', justifyContent: 'center' },
  siraYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.beyaz },
  ad: { fontFamily: yazi.govdeKalin, fontSize: 19, color: renk.koyu },
  alt: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri, marginTop: 2 },
  rozet: { borderRadius: kose.hap, paddingHorizontal: 9, paddingVertical: 3 },
  rozetYazi: { fontFamily: yazi.govdeKalin, fontSize: 12 },
  bolum: { fontFamily: yazi.govdeKalin, fontSize: 13, letterSpacing: 1, color: renk.gri, marginTop: 14, marginBottom: 8 },
  baslik: { fontFamily: yazi.baslik, fontSize: 28, color: renk.koyu },
  aciklama: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri, marginTop: 4, marginBottom: 8 },
  bos: {
    backgroundColor: renk.beyaz, borderWidth: 1, borderStyle: 'dashed', borderColor: renk.cizgi, borderRadius: 16,
    padding: 24, alignItems: 'center',
  },
  bosYazi: { fontFamily: yazi.govde, fontSize: 16, color: renk.gri, textAlign: 'center' },
  hata: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.hata, marginVertical: 8 },
  islemSatiri: {
    flexDirection: 'row', backgroundColor: renk.beyaz, borderWidth: 1, borderTopWidth: 0, borderColor: renk.cizgi,
    borderBottomLeftRadius: 16, borderBottomRightRadius: 16,
  },
  islem: { flex: 1, minHeight: 52, alignItems: 'center', justifyContent: 'center' },
  islemYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.bostan },
});
