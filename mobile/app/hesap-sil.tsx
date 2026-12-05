// Hesabımı sil (talimat 05.12-5 B.1 · Play 2023 politikası · Apple 5.1.1(v)).
// İki aşama: önce ne olacağı okunur, sonra şifreyle onaylanır. Kural sunucuda
// (hesaplar/islemler.hesap_kapat): hesap kapatılır, kişisel bilgi silinir, fatura kayıtları kalır;
// açık siparişte kapatmaz ve sunucunun cümlesi olduğu gibi gösterilir.

import { useState } from 'react';
import { Alert, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { api, ApiHatasi } from '../api/istemci';
import { FormKaydirma, Girdi, st as fst } from '../bilesenler/form';
import { Dugme, UstCubuk } from '../bilesenler/ortak';
import { useOturum } from '../bilesenler/oturum';
import { kose, renk, yazi } from '../tema';

const NE_OLUR = [
  'Hesabınız kapatılır, bir daha bu hesapla giriş yapılamaz.',
  'Adınız, telefon numaranız, e-posta adresiniz ve kayıtlı adresleriniz hesaptan silinir.',
  'Kampanya bildirimleri durur.',
  'Geçmiş siparişlerinizin fatura kayıtları yasal saklama süresi boyunca tutulur (Vergi Usul Kanunu, 6563 sayılı Kanun).',
  'Teslim edilmemiş siparişiniz varsa önce o tamamlanmalı ya da iptal edilmelidir.',
];

export default function HesapSilEkrani() {
  const router = useRouter();
  const { cikisYap } = useOturum();
  const [asama, setAsama] = useState<1 | 2>(1);
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState('');
  const [bekliyor, setBekliyor] = useState(false);

  const kapat = async () => {
    if (!sifre || bekliyor) return;
    setBekliyor(true);
    setHata('');
    try {
      const { mesaj } = await api.hesapSil(sifre);
      await cikisYap();
      Alert.alert('Hesabınız kapatıldı', mesaj);
    } catch (e) {
      setHata(e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.');
      setBekliyor(false);
    }
  };

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik="Hesabımı sil" />
      <FormKaydirma>
        <View style={st.kutu}>
          <Text style={st.kutuBaslik}>Silince ne olur?</Text>
          {NE_OLUR.map((m) => (
            <View key={m} style={st.madde}>
              <Text style={st.nokta}>•</Text>
              <Text style={st.maddeYazi}>{m}</Text>
            </View>
          ))}
        </View>

        {asama === 1 ? (
          <>
            <Dugme yazi="Devam et" tur="tehlike" onPress={() => setAsama(2)} style={{ marginTop: 18 }} />
            <Dugme yazi="Vazgeç" tur="ikincil" onPress={() => router.back()} style={{ marginTop: 10 }} />
          </>
        ) : (
          <>
            <Girdi etiket="Onaylamak için şifreniz" value={sifre} onChangeText={setSifre} secureTextEntry
              autoComplete="current-password" returnKeyType="done" onSubmitEditing={kapat} autoFocus />
            {hata ? <Text style={fst.hata}>{hata}</Text> : null}
            <Dugme yazi="Hesabımı kalıcı olarak kapat" tur="tehlike" onPress={kapat} kapali={!sifre}
              bekliyor={bekliyor} style={{ marginTop: 18 }} />
            <Dugme yazi="Vazgeç" tur="ikincil" onPress={() => router.back()} style={{ marginTop: 10 }} />
          </>
        )}
      </FormKaydirma>
    </View>
  );
}

const st = StyleSheet.create({
  kutu: { backgroundColor: renk.beyaz, borderRadius: kose.kart, borderWidth: 1, borderColor: renk.cizgi, padding: 16 },
  kutuBaslik: { fontFamily: yazi.baslik, fontSize: 20, color: renk.koyu, marginBottom: 8 },
  madde: { flexDirection: 'row', gap: 8, marginTop: 6 },
  nokta: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.gri },
  maddeYazi: { flex: 1, fontFamily: yazi.govde, fontSize: 15, lineHeight: 22, color: renk.koyu },
});
