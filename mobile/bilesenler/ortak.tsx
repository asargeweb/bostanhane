// Birden çok ekranda kullanılan parçalar: kategori ikonu, iskelet, hata, düğme, üst çubuk, onay kutusu.

import type { ReactNode } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import type { DimensionValue, StyleProp, ViewStyle } from 'react-native';
import { useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { DOKUNMA, kose, renk, yazi } from '../tema';
import { Findik, Geri, Kavanoz, Sut, Tik, Yaprak } from './ikonlar';

// Ürün görseli henüz yok (nesne deposu kurulmadı): kategoriye göre çizgi ikon.
// Tanınmayan kategoride yaprak (talimat 5 Aralık §1).
export function KategoriIkonu({ slug, boyut = 28 }: { slug: string; boyut?: number }) {
  const r = renk.bostan;
  if (/gunluk|yumurta|sut/.test(slug)) return <Sut boyut={boyut} renk={r} />;
  if (/yoresel|bal|recel/.test(slug)) return <Kavanoz boyut={boyut} renk={r} />;
  if (/kuruyemis|bakliyat|kuru/.test(slug)) return <Findik boyut={boyut} renk={r} />;
  return <Yaprak boyut={boyut} renk={r} />;
}

export function IskeletKutu({ h, w = '100%', mb = 12 }: { h: number; w?: DimensionValue; mb?: number }) {
  return <View style={{ height: h, width: w, backgroundColor: renk.cizgi, borderRadius: kose.kart, marginBottom: mb }} />;
}

export function HataEkrani({ mesaj, tekrar }: { mesaj: string; tekrar: () => void }) {
  return (
    <View style={s.ortala}>
      <Text style={s.hataYazi}>{mesaj}</Text>
      <Dugme yazi="Tekrar dene" onPress={tekrar} style={{ marginTop: 16 }} />
    </View>
  );
}

type DugmeOzellik = {
  yazi: string;
  onPress: () => void;
  tur?: 'ana' | 'ikincil' | 'tehlike';
  kapali?: boolean;
  bekliyor?: boolean;
  style?: StyleProp<ViewStyle>;
};

export function Dugme({ yazi: metin, onPress, tur = 'ana', kapali, bekliyor, style }: DugmeOzellik) {
  const ana = tur === 'ana';
  return (
    <Pressable
      onPress={onPress}
      disabled={kapali || bekliyor}
      accessibilityRole="button"
      style={({ pressed }) => [
        s.dugme,
        ana ? { backgroundColor: renk.bostan } : { backgroundColor: renk.beyaz, borderWidth: 1, borderColor: tur === 'tehlike' ? renk.hata : renk.cizgi },
        (kapali || bekliyor) && { opacity: 0.5 },
        pressed && { opacity: 0.85 },
        style,
      ]}
    >
      <Text style={[s.dugmeYazi, { color: ana ? renk.beyaz : tur === 'tehlike' ? renk.hata : renk.bostan }]}>
        {bekliyor ? 'Bekleyin…' : metin}
      </Text>
    </Pressable>
  );
}

/** Sekme dışı ekranların üstü: geri düğmesi + başlık. */
export function UstCubuk({ baslik }: { baslik: string }) {
  const router = useRouter();
  const ust = useSafeAreaInsets().top;
  return (
    <View style={[s.ustCubuk, { paddingTop: ust + 4 }]}>
      <Pressable
        style={s.geri}
        onPress={() => (router.canGoBack() ? router.back() : router.replace('/'))}
        accessibilityLabel="Geri"
      >
        <Geri renk={renk.bostan} />
      </Pressable>
      <Text style={s.ustBaslik} numberOfLines={1}>{baslik}</Text>
    </View>
  );
}

/** Modal ekranın üstü: başlık + kapat (geri oku yerine; modal yığına girmiyor). */
export function UstCubukKapat({ baslik, kapat }: { baslik: string; kapat: () => void }) {
  const ust = useSafeAreaInsets().top;
  return (
    <View style={[s.ustCubuk, { paddingTop: ust + 4 }]}>
      <Pressable style={s.geri} onPress={kapat} accessibilityLabel="Kapat">
        <Geri renk={renk.bostan} />
      </Pressable>
      <Text style={s.ustBaslik} numberOfLines={1}>{baslik}</Text>
    </View>
  );
}

export function OnayKutusu({ secili, onPress, children }: { secili: boolean; onPress: () => void; children: ReactNode }) {
  return (
    <Pressable style={s.onaySatir} onPress={onPress} accessibilityRole="checkbox" accessibilityState={{ checked: secili }}>
      <View style={[s.onayKutu, secili && { backgroundColor: renk.bostan, borderColor: renk.bostan }]}>
        {secili ? <Tik renk={renk.beyaz} /> : null}
      </View>
      <View style={{ flex: 1 }}>{children}</View>
    </Pressable>
  );
}

export function Rozet({ yazi: metin, tur }: { yazi: string; tur: 'taze' | 'kargo' }) {
  const taze = tur === 'taze';
  return (
    <View style={[s.rozet, { backgroundColor: taze ? renk.yesilZemin : renk.sariZemin }]}>
      <Text style={[s.rozetYazi, { color: taze ? renk.bostan : renk.harman }]}>{metin}</Text>
    </View>
  );
}

export const s = StyleSheet.create({
  ortala: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24 },
  hataYazi: { fontFamily: yazi.govde, fontSize: 16, color: renk.koyu, textAlign: 'center' },
  dugme: {
    minHeight: 52, borderRadius: kose.hap, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 24,
  },
  dugmeYazi: { fontFamily: yazi.govdeKalin, fontSize: 16 },
  ustCubuk: {
    flexDirection: 'row', alignItems: 'center', paddingHorizontal: 8, paddingBottom: 6,
    backgroundColor: renk.krem, borderBottomWidth: 1, borderBottomColor: renk.cizgi,
  },
  geri: { width: DOKUNMA, height: DOKUNMA, alignItems: 'center', justifyContent: 'center' },
  ustBaslik: { flex: 1, fontFamily: yazi.baslik, fontSize: 19, color: renk.koyu, marginLeft: 4 },
  onaySatir: { flexDirection: 'row', alignItems: 'center', minHeight: DOKUNMA, paddingVertical: 4 },
  onayKutu: {
    width: 26, height: 26, borderRadius: 7, borderWidth: 1.5, borderColor: renk.acikGri,
    alignItems: 'center', justifyContent: 'center', marginRight: 12, backgroundColor: renk.beyaz,
  },
  rozet: { borderRadius: kose.hap, paddingHorizontal: 8, paddingVertical: 3, alignSelf: 'flex-start' },
  rozetYazi: { fontFamily: yazi.govdeKalin, fontSize: 10.5 },
});
