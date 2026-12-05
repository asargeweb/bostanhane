// "Mahallemize de gelin": hizmet alanı dışındaki kişi mahallesini bırakır (POST /mahalle-talebi/).
// Girişsiz de açılır. Kural sunucuda (hesaplar/islemler.py): aynı kişi aynı mahalleyi iki kez
// yazarsa kayıt çoğalmaz, zaten gittiğimiz mahalle için kayıt açılmaz — cümlesi olduğu gibi gösterilir.

import { useEffect, useState } from 'react';
import {
  KeyboardAvoidingView, Linking, Platform, ScrollView, StyleSheet, Text, TextInput, View,
} from 'react-native';
import { useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiHatasi, SITE } from '../api/istemci';
import type { MahalleTalebiCevabi } from '../api/turler';
import MahalleSecici, { BOS_SECIM, secimTamam } from '../bilesenler/MahalleSecici';
import type { MahalleSecimi } from '../bilesenler/MahalleSecici';
import { Dugme, OnayKutusu, UstCubuk } from '../bilesenler/ortak';
import { useOturum } from '../bilesenler/oturum';
import { kose, renk, yazi } from '../tema';

export default function MahallemEkrani() {
  const router = useRouter();
  const { girisli } = useOturum();
  const alt = useSafeAreaInsets().bottom;
  const [secim, setSecim] = useState<MahalleSecimi>(BOS_SECIM);
  const [adSoyad, setAdSoyad] = useState('');
  const [telefon, setTelefon] = useState('');
  const [eposta, setEposta] = useState('');
  const [kvkk, setKvkk] = useState(false);
  const [hata, setHata] = useState('');
  const [alanHatalari, setAlanHatalari] = useState<Record<string, string[]>>({});
  const [sonuc, setSonuc] = useState<MahalleTalebiCevabi | null>(null);
  const [bekliyor, setBekliyor] = useState(false);

  // Üyenin bilgileri önceden dolsun; yazmasın.
  useEffect(() => {
    if (!girisli) return;
    api.ben().then((u) => {
      setAdSoyad((a) => a || u.ad_soyad);
      setTelefon((t) => t || u.telefon);
      setEposta((e) => e || u.eposta);
    }).catch(() => {});
  }, [girisli]);

  const gonderilebilir = secimTamam(secim) && adSoyad.trim() && telefon.length === 10 && kvkk && !bekliyor;

  const gonder = async () => {
    if (!gonderilebilir || !secim.il || !secim.ilce) return;
    setBekliyor(true);
    setHata('');
    setAlanHatalari({});
    try {
      setSonuc(await api.mahalleTalebi({
        il: secim.il.id, ilce: secim.ilce.id,
        mahalle: secim.listeVar ? secim.mahalle?.id ?? null : null,
        mahalle_adi: secim.listeVar ? '' : secim.mahalleAdi.trim(),
        ad_soyad: adSoyad.trim(), telefon, eposta: eposta.trim(), kvkk_onayi: kvkk,
      }));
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

  if (sonuc) {
    const geliyoruz = sonuc.sonuc === 'zaten_geliyoruz';
    return (
      <View style={{ flex: 1 }}>
        <UstCubuk baslik="Mahallenize gelelim" />
        <View style={{ padding: 16 }}>
          <View style={[st.sonuc, { backgroundColor: renk.yesilZemin }]}>
            <Text style={st.sonucYazi}>{sonuc.mesaj}</Text>
          </View>
          {geliyoruz && !girisli ? (
            <Dugme yazi="Üye olun" onPress={() => router.replace('/kayit')} style={{ marginTop: 16 }} />
          ) : null}
          <Dugme yazi="Geri dön" tur="ikincil" onPress={() => router.back()} style={{ marginTop: 12 }} />
        </View>
      </View>
    );
  }

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik="Mahallenize gelelim" />
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={{ padding: 16, paddingBottom: 32 + alt }} keyboardShouldPersistTaps="handled">
          <Text style={st.aciklama}>
            Yeni mahalleye, oradan gelen talebe bakarak açılıyoruz. Mahallenizi bırakın; geldiğimizde ilk size haber verelim.
          </Text>

          <MahalleSecici secim={secim} degisti={setSecim} />
          {alanHatasi('mahalle')}
          {alanHatasi('mahalle_adi')}

          <Text style={st.etiket}>Ad soyad</Text>
          <TextInput style={st.girdi} value={adSoyad} onChangeText={setAdSoyad} autoComplete="name" />
          {alanHatasi('ad_soyad')}

          <Text style={st.etiket}>Telefon</Text>
          <View style={[st.girdi, { flexDirection: 'row', alignItems: 'center' }]}>
            <Text style={st.onek}>+90</Text>
            <TextInput
              style={{ flex: 1, fontFamily: yazi.govde, fontSize: 16, color: renk.koyu, minHeight: 50 }}
              value={telefon}
              onChangeText={(t) => setTelefon(t.replace(/\D/g, '').replace(/^0/, '').slice(0, 10))}
              placeholder="532 111 22 33"
              placeholderTextColor={renk.acikGri}
              keyboardType="phone-pad"
              maxLength={10}
            />
          </View>
          {alanHatasi('telefon')}

          <Text style={st.etiket}>E-posta (isteğe bağlı)</Text>
          <TextInput style={st.girdi} value={eposta} onChangeText={setEposta} keyboardType="email-address" autoCapitalize="none" />
          {alanHatasi('eposta')}

          <View style={{ marginTop: 14 }}>
            <OnayKutusu secili={kvkk} onPress={() => setKvkk(!kvkk)}>
              <Text style={st.onayYazi}>
                <Text style={st.onayBag} onPress={() => Linking.openURL(SITE + 'aydinlatma-metni/')}>Aydınlatma metnini</Text>
                {' '}okudum; mahalleme gelindiğinde bana ulaşılmasını kabul ediyorum.
              </Text>
            </OnayKutusu>
            {alanHatasi('kvkk_onayi')}
          </View>

          {hata ? <Text style={st.hata}>{hata}</Text> : null}
          <Dugme yazi="Gönder" onPress={gonder} kapali={!gonderilebilir} bekliyor={bekliyor} style={{ marginTop: 16 }} />
        </ScrollView>
      </KeyboardAvoidingView>
    </View>
  );
}

const st = StyleSheet.create({
  aciklama: { fontFamily: yazi.govde, fontSize: 15, color: renk.koyu, lineHeight: 22 },
  etiket: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.koyu, marginTop: 12, marginBottom: 6 },
  girdi: {
    minHeight: 52, backgroundColor: renk.beyaz, borderWidth: 1, borderColor: renk.cizgi, borderRadius: kose.kart,
    paddingHorizontal: 14, fontFamily: yazi.govde, fontSize: 16, color: renk.koyu,
  },
  onek: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.gri, marginRight: 8 },
  alanHata: { fontFamily: yazi.govdeKalin, fontSize: 13, color: renk.hata, marginTop: 4 },
  hata: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.hata, marginTop: 12, lineHeight: 20 },
  onayYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, lineHeight: 20 },
  onayBag: { fontFamily: yazi.govdeKalin, color: renk.bostan, textDecorationLine: 'underline' },
  sonuc: { padding: 16, borderRadius: kose.kart },
  sonucYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.bostan, lineHeight: 23 },
});
