// Hesabım: ad soyad, telefon, Adreslerim, Şifre değiştir; en altta Çıkış yap.
// Çıkış token'ı telefonun kasasından siler; kök düzen (Stack.Protected) Giriş'e döndürür.

import { useCallback, useState } from 'react';
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../../api/istemci';
import type { Uye } from '../../api/turler';
import { Ileri } from '../../bilesenler/ikonlar';
import { Dugme, IskeletKutu } from '../../bilesenler/ortak';
import { useOturum } from '../../bilesenler/oturum';
import { DOKUNMA, kose, renk, yazi } from '../../tema';
import { telefonYaz } from '../../yardimci';

function Satir({ yazi: metin, alt, onPress }: { yazi: string; alt?: string; onPress: () => void }) {
  return (
    <Pressable style={st.satir} onPress={onPress} accessibilityRole="button">
      <View style={{ flex: 1 }}>
        <Text style={st.satirYazi}>{metin}</Text>
        {alt ? <Text style={st.satirAlt} numberOfLines={1}>{alt}</Text> : null}
      </View>
      <Ileri renk={renk.acikGri} />
    </Pressable>
  );
}

export default function HesabimEkrani() {
  const router = useRouter();
  const ust = useSafeAreaInsets().top;
  const { uye: oturumUyesi, cikisYap } = useOturum();
  const [uye, setUye] = useState<Uye | null>(oturumUyesi);
  const [yenileniyor, setYenileniyor] = useState(false);
  const [cikiyor, setCikiyor] = useState(false);

  // Adres eklenip dönülünce sayı ve varsayılan güncel görünsün.
  const yukle = useCallback(async () => {
    try {
      setUye(await api.ben());
    } catch {
      // Ağ yoksa eldeki bilgi kalır; çıkış yine çalışır.
    }
  }, []);
  useFocusEffect(useCallback(() => { yukle(); }, [yukle]));

  const adresler = uye?.adresler ?? [];
  const varsayilan = adresler.find((a) => a.varsayilan);
  const adresAlti = adresler.length === 0
    ? 'Henüz adres yok'
    : `${varsayilan ? `${varsayilan.baslik} · ${varsayilan.mahalle.ad}` : ''}${adresler.length > 1 ? ` (+${adresler.length - 1})` : ''}`;

  return (
    <ScrollView
      style={{ flex: 1 }}
      contentContainerStyle={{ paddingTop: ust + 8, paddingHorizontal: 16, paddingBottom: 24, flexGrow: 1 }}
      refreshControl={<RefreshControl refreshing={yenileniyor} onRefresh={async () => {
        setYenileniyor(true); await yukle(); setYenileniyor(false);
      }} />}
    >
      <Text style={st.baslik}>Hesabım</Text>

      {uye ? (
        <View style={st.kart}>
          <Text style={st.ad}>{uye.ad_soyad}</Text>
          <Text style={st.telefon}>{telefonYaz(uye.telefon)}</Text>
          {uye.eposta ? <Text style={st.telefon}>{uye.eposta}</Text> : null}
        </View>
      ) : (
        <IskeletKutu h={86} />
      )}

      <View style={[st.kart, { paddingVertical: 0 }]}>
        <Satir yazi="Adreslerim" alt={uye ? adresAlti : undefined} onPress={() => router.push('/adresler')} />
        <View style={st.ayrac} />
        <Satir yazi="Şifre değiştir" onPress={() => router.push('/sifre')} />
      </View>

      <View style={{ flex: 1 }} />
      <Dugme
        yazi="Çıkış yap"
        tur="tehlike"
        bekliyor={cikiyor}
        onPress={async () => { setCikiyor(true); await cikisYap(); }}
        style={{ marginTop: 24 }}
      />
    </ScrollView>
  );
}

const st = StyleSheet.create({
  baslik: { fontFamily: yazi.baslik, fontSize: 28, color: renk.koyu, marginBottom: 12 },
  kart: {
    backgroundColor: renk.beyaz, borderRadius: kose.kart, borderWidth: 1, borderColor: renk.cizgi,
    paddingHorizontal: 16, paddingVertical: 14, marginBottom: 12,
  },
  ad: { fontFamily: yazi.baslik, fontSize: 20, color: renk.koyu },
  telefon: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri, marginTop: 4 },
  satir: { flexDirection: 'row', alignItems: 'center', minHeight: DOKUNMA + 16, paddingVertical: 8 },
  satirYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.koyu },
  satirAlt: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri, marginTop: 2 },
  ayrac: { height: 1, backgroundColor: renk.cizgi },
});
