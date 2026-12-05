// Şifre değiştir (POST /sifre/). Kurallar web'dekiyle aynı (Django şifre denetimi, sunucuda).
// Oturum kapanmaz: token sunucuda silinmiyor.

import { useState } from 'react';
import { KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiHatasi } from '../api/istemci';
import { Dugme, UstCubuk } from '../bilesenler/ortak';
import { kose, renk, yazi } from '../tema';

export default function SifreEkrani() {
  const router = useRouter();
  const alt = useSafeAreaInsets().bottom;
  const [eski, setEski] = useState('');
  const [yeni, setYeni] = useState('');
  const [yeni2, setYeni2] = useState('');
  const [hata, setHata] = useState('');
  const [alanHatalari, setAlanHatalari] = useState<Record<string, string[]>>({});
  const [bekliyor, setBekliyor] = useState(false);
  const [bitti, setBitti] = useState('');

  const uyusmuyor = yeni2.length > 0 && yeni !== yeni2;
  const gonderilebilir = eski.length > 0 && yeni.length > 0 && yeni === yeni2 && !bekliyor;

  const gonder = async () => {
    if (!gonderilebilir) return;
    setBekliyor(true);
    setHata('');
    setAlanHatalari({});
    try {
      setBitti((await api.sifreDegistir(eski, yeni)).mesaj);
    } catch (e) {
      if (e instanceof ApiHatasi) {
        setHata(e.message);
        setAlanHatalari(e.alanlar);
      } else {
        setHata('Beklenmeyen bir sorun oldu.');
      }
    } finally {
      setBekliyor(false);
    }
  };

  const alanHatasi = (ad: string) =>
    alanHatalari[ad]?.length ? <Text style={st.alanHata}>{alanHatalari[ad].join(' ')}</Text> : null;

  if (bitti) {
    return (
      <View style={{ flex: 1 }}>
        <UstCubuk baslik="Şifre değiştir" />
        <View style={{ padding: 16 }}>
          <View style={st.sonuc}><Text style={st.sonucYazi}>{bitti}</Text></View>
          <Dugme yazi="Hesabıma dön" onPress={() => router.back()} style={{ marginTop: 16 }} />
        </View>
      </View>
    );
  }

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik="Şifre değiştir" />
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={{ padding: 16, paddingBottom: 32 + alt }} keyboardShouldPersistTaps="handled">
          <Text style={st.etiket}>Şu anki şifreniz</Text>
          <TextInput style={st.girdi} value={eski} onChangeText={setEski} secureTextEntry autoComplete="current-password" />
          {alanHatasi('eski_sifre')}

          <Text style={st.etiket}>Yeni şifre</Text>
          <TextInput style={st.girdi} value={yeni} onChangeText={setYeni} secureTextEntry autoComplete="new-password" />
          {alanHatasi('yeni_sifre')}

          <Text style={st.etiket}>Yeni şifre (tekrar)</Text>
          <TextInput style={st.girdi} value={yeni2} onChangeText={setYeni2} secureTextEntry autoComplete="new-password" />
          {uyusmuyor ? <Text style={st.alanHata}>Şifreler aynı değil.</Text> : null}

          {hata ? <Text style={st.hata}>{hata}</Text> : null}
          <Dugme yazi="Şifreyi değiştir" onPress={gonder} kapali={!gonderilebilir} bekliyor={bekliyor} style={{ marginTop: 18 }} />
        </ScrollView>
      </KeyboardAvoidingView>
    </View>
  );
}

const st = StyleSheet.create({
  etiket: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.koyu, marginTop: 12, marginBottom: 6 },
  girdi: {
    minHeight: 52, backgroundColor: renk.beyaz, borderWidth: 1, borderColor: renk.cizgi, borderRadius: kose.kart,
    paddingHorizontal: 14, fontFamily: yazi.govde, fontSize: 16, color: renk.koyu,
  },
  alanHata: { fontFamily: yazi.govdeKalin, fontSize: 13, color: renk.hata, marginTop: 4 },
  hata: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.hata, marginTop: 12, lineHeight: 20 },
  sonuc: { padding: 16, borderRadius: kose.kart, backgroundColor: renk.yesilZemin },
  sonucYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.bostan, lineHeight: 23 },
});
