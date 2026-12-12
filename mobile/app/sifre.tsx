// Şifre değiştir (POST /sifre/). Kurallar web'dekiyle aynı (Django şifre denetimi, sunucuda);
// sunucunun cümlesi olduğu gibi gösterilir. Sunucu eski token'ı silip yenisini döndürür (öteki
// cihazlardaki oturumlar kapansın diye); yenisi kasaya yazılır, bu telefonda oturum sürer.

import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { api, ApiHatasi, tokenYaz } from '../api/istemci';
import { FormKaydirma, Girdi, st as fst, useSiradakiler } from '../bilesenler/form';
import { Dugme, UstCubuk } from '../bilesenler/ortak';
import { kose, renk, yazi } from '../tema';

export default function SifreEkrani() {
  const router = useRouter();
  const [eski, setEski] = useState('');
  const [yeni, setYeni] = useState('');
  const [yeni2, setYeni2] = useState('');
  const [hata, setHata] = useState('');
  const [alanHatalari, setAlanHatalari] = useState<Record<string, string[]>>({});
  const [bekliyor, setBekliyor] = useState(false);
  const [bitti, setBitti] = useState('');
  const s = useSiradakiler(3);

  const uyusmuyor = yeni2.length > 0 && yeni !== yeni2;
  const gonderilebilir = eski.length > 0 && yeni.length > 0 && yeni === yeni2 && !bekliyor;

  const gonder = async () => {
    if (!gonderilebilir) return;
    setBekliyor(true);
    setHata('');
    setAlanHatalari({});
    try {
      const cevap = await api.sifreDegistir(eski, yeni);
      if (cevap.token) await tokenYaz(cevap.token);
      setBitti(cevap.mesaj);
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
      <FormKaydirma>
        <Girdi ref={s.ref(0)} etiket="Şu anki şifreniz" value={eski} onChangeText={setEski} secureTextEntry
          autoComplete="current-password" onSubmitEditing={s.sonraki(0)} hata={alanHatalari.eski_sifre} />
        <Girdi ref={s.ref(1)} etiket="Yeni şifre" value={yeni} onChangeText={setYeni} secureTextEntry
          autoComplete="new-password" onSubmitEditing={s.sonraki(1)} hata={alanHatalari.yeni_sifre} />
        <Girdi ref={s.ref(2)} etiket="Yeni şifre (tekrar)" value={yeni2} onChangeText={setYeni2} secureTextEntry
          autoComplete="new-password" returnKeyType="done" onSubmitEditing={gonder}
          hata={uyusmuyor ? ['Şifreler aynı değil.'] : undefined} />
        {hata ? <Text style={fst.hata}>{hata}</Text> : null}
        <Dugme yazi="Şifreyi değiştir" onPress={gonder} kapali={!gonderilebilir} bekliyor={bekliyor} style={{ marginTop: 18 }} />
      </FormKaydirma>
    </View>
  );
}

const st = StyleSheet.create({
  sonuc: { padding: 16, borderRadius: kose.kart, backgroundColor: renk.yesilZemin },
  sonucYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.bostan, lineHeight: 23 },
});
