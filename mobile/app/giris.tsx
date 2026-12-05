// Giriş: koyu yeşil zemin, ortada logo; altta krem kart (telefon + şifre).
// Telefon 10 hane yazılır ("5321112233"), +90 öneki yalnızca görünüş — sunucu öneksiz bekliyor.

import { useRef, useState } from 'react';
import {
  ActivityIndicator, Pressable, ScrollView,
  StyleSheet, Text, TextInput, View,
} from 'react-native';
import type { TextInputInstance } from 'react-native';
import { useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { SvgXml } from 'react-native-svg';
import { ApiHatasi } from '../api/istemci';
import { logoDikeyNegatif } from '../bilesenler/logoSvg';
import { useKlavyeKaydirma } from '../bilesenler/form';
import { useOturum } from '../bilesenler/oturum';
import { DOKUNMA, kose, renk, yazi } from '../tema';

export default function Giris() {
  const { girisYap } = useOturum();
  const router = useRouter();
  const klavye = useKlavyeKaydirma();
  const alt = useSafeAreaInsets().bottom;
  const [telefon, setTelefon] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState('');
  const [bekliyor, setBekliyor] = useState(false);
  const sifreKutusu = useRef<TextInputInstance>(null);

  const gonderilebilir = telefon.length === 10 && sifre.length > 0 && !bekliyor;

  async function gonder() {
    if (!gonderilebilir) return;
    setHata('');
    setBekliyor(true);
    try {
      await girisYap(telefon, sifre);
      // Başarılıysa kök düzen (Stack.Protected) kendiliğinden vitrine geçirir.
    } catch (e) {
      setHata(e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.');
      setBekliyor(false);
    }
  }

  return (
    <View style={s.zemin}>
      {/* Klavye: bilesenler/form.tsx → useKlavyeKaydirma (Android 15 kenardan kenara çizimde de çalışır). */}
      <ScrollView {...klavye.ozellikler} contentContainerStyle={{ flexGrow: 1, paddingBottom: klavye.bosluk }}>
        <View style={s.ust}>
          <SvgXml xml={logoDikeyNegatif} width={176} height={120} />
          <Text style={s.slogan}>Mahallenizin manavı, teslim gününde kapınızda</Text>
        </View>

        <View style={[s.kart, { paddingBottom: 24 + alt }]}>
          <Text style={s.baslik}>Telefonunuzla girin</Text>
          <Text style={s.aciklama}>Kullanıcı adı yok. Numaranız hesabınızdır.</Text>

          <Text style={s.etiket}>Telefon</Text>
          <View style={s.kutu}>
            <Text style={s.onek}>+90</Text>
            <TextInput onFocus={klavye.odakliyiGoster}
              style={s.girdi}
              value={telefon}
              onChangeText={(t) => setTelefon(t.replace(/\D/g, '').replace(/^0/, '').slice(0, 10))}
              placeholder="532 111 22 33"
              placeholderTextColor={renk.acikGri}
              keyboardType="phone-pad"
              autoComplete="tel"
              textContentType="telephoneNumber"
              maxLength={10}
              returnKeyType="next"
              submitBehavior="submit"
              onSubmitEditing={() => sifreKutusu.current?.focus()}
            />
          </View>

          <Text style={s.etiket}>Şifre</Text>
          <View style={s.kutu}>
            <TextInput onFocus={klavye.odakliyiGoster}
              ref={sifreKutusu}
              style={s.girdi}
              value={sifre}
              onChangeText={setSifre}
              secureTextEntry
              autoComplete="current-password"
              textContentType="password"
              onSubmitEditing={gonder}
              returnKeyType="go"
            />
          </View>

          {hata ? <Text style={s.hata}>{hata}</Text> : null}

          <Pressable
            onPress={gonder}
            disabled={!gonderilebilir}
            style={({ pressed }) => [s.dugme, (!gonderilebilir || pressed) && { opacity: 0.6 }]}
            accessibilityRole="button"
          >
            {bekliyor
              ? <ActivityIndicator color={renk.beyaz} />
              : <Text style={s.dugmeYazi}>Giriş yap</Text>}
          </Pressable>

          <Pressable style={s.baglanti} onPress={() => router.push('/kayit')}>
            <Text style={s.baglantiYazi}>
              Hesabınız yok mu? <Text style={s.vurgu}>Üye olun</Text>
            </Text>
          </Pressable>

          <View style={s.ayrac} />

          <Pressable style={s.baglanti} onPress={() => router.push('/mahallem')}>
            <Text style={s.baglantiYazi}>
              Mahallenize henüz gelmiyor muyuz? <Text style={s.vurgu}>Mahallenizi yazın</Text>
            </Text>
          </Pressable>
        </View>
      </ScrollView>
    </View>
  );
}

const s = StyleSheet.create({
  zemin: { flex: 1, backgroundColor: renk.bostan },
  ust: { flex: 1, minHeight: 280, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 32, paddingTop: 48 },
  slogan: { fontFamily: yazi.govde, fontSize: 16, color: renk.krem, textAlign: 'center', marginTop: 20, opacity: 0.9 },
  kart: {
    backgroundColor: renk.krem, borderTopLeftRadius: 24, borderTopRightRadius: 24,
    paddingHorizontal: 24, paddingTop: 28,
  },
  baslik: { fontFamily: yazi.baslik, fontSize: 24, color: renk.koyu },
  aciklama: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri, marginTop: 4, marginBottom: 20 },
  etiket: { fontFamily: yazi.govdeKalin, fontSize: 13, color: renk.gri, marginBottom: 6 },
  kutu: {
    flexDirection: 'row', alignItems: 'center', minHeight: 52, backgroundColor: renk.beyaz,
    borderWidth: 1, borderColor: renk.cizgi, borderRadius: kose.kart, paddingHorizontal: 14, marginBottom: 14,
  },
  onek: { fontFamily: yazi.govdeKalin, fontSize: 17, color: renk.koyu, marginRight: 10 },
  girdi: { flex: 1, minHeight: DOKUNMA, fontFamily: yazi.govde, fontSize: 17, color: renk.koyu },
  hata: { fontFamily: yazi.govde, fontSize: 14, color: renk.hata, marginBottom: 12 },
  dugme: {
    minHeight: 52, borderRadius: kose.hap, backgroundColor: renk.bostan,
    alignItems: 'center', justifyContent: 'center', marginTop: 4,
  },
  dugmeYazi: { fontFamily: yazi.govdeKalin, fontSize: 17, color: renk.beyaz },
  baglanti: { minHeight: DOKUNMA, justifyContent: 'center', alignItems: 'center', marginTop: 8 },
  baglantiYazi: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri, textAlign: 'center' },
  vurgu: { fontFamily: yazi.govdeKalin, color: renk.bostan },
  ayrac: { height: StyleSheet.hairlineWidth, backgroundColor: renk.cizgi, marginVertical: 8 },
});
