// Üye ol: önce mahalle (kurye geliyor mu, kargo mu — GET /hizmet-alani/), sonra bilgiler (POST /kayit/).
// Hizmet alanı dışındaki kişi geri çevrilmez: kargo bilgisiyle kayda devam eder.
// Mahalle sunucuya kayıtla gitmiyor: adres (sokak, bina) sonra ekleniyor; burada yalnızca bilgi veriyor.

import { useEffect, useState } from 'react';
import {
  KeyboardAvoidingView, Linking, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View,
} from 'react-native';
import { useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiHatasi, SITE } from '../api/istemci';
import type { HizmetAlani } from '../api/turler';
import MahalleSecici, { BOS_SECIM, secimTamam } from '../bilesenler/MahalleSecici';
import type { MahalleSecimi } from '../bilesenler/MahalleSecici';
import { Dugme, OnayKutusu, UstCubuk } from '../bilesenler/ortak';
import { useOturum } from '../bilesenler/oturum';
import { DOKUNMA, kose, renk, yazi } from '../tema';

function HizmetKutusu({ bilgi, mahalleTalebi }: { bilgi: HizmetAlani; mahalleTalebi: () => void }) {
  if (bilgi.yerel_teslimat) {
    return (
      <View style={[st.bilgi, { backgroundColor: renk.yesilZemin }]}>
        <Text style={[st.bilgiBaslik, { color: renk.bostan }]}>{bilgi.mahalle.ad} mahallesine kuryemiz geliyor.</Text>
        {bilgi.teslim_gunleri ? <Text style={st.bilgiYazi}>Teslim günleri: {bilgi.teslim_gunleri}</Text> : null}
      </View>
    );
  }
  return (
    <View style={[st.bilgi, { backgroundColor: renk.sariZemin }]}>
      <Text style={[st.bilgiBaslik, { color: renk.harman }]}>{bilgi.mahalle.ad} mahallesine kuryemiz henüz gitmiyor.</Text>
      <Text style={st.bilgiYazi}>
        Dayanıklı ürünleri kargo ile gönderiyoruz; üye olup devam edebilirsiniz.
        {bilgi.kargo?.not ? ` ${bilgi.kargo.not}` : ''}
      </Text>
      <Pressable style={st.bag} onPress={mahalleTalebi}>
        <Text style={st.bagYazi}>Mahallenize gelmemizi isteyin</Text>
      </Pressable>
    </View>
  );
}

export default function KayitEkrani() {
  const router = useRouter();
  const { kayitOl } = useOturum();
  const alt = useSafeAreaInsets().bottom;
  const [secim, setSecim] = useState<MahalleSecimi>(BOS_SECIM);
  const [hizmet, setHizmet] = useState<HizmetAlani | null>(null);
  const [adSoyad, setAdSoyad] = useState('');
  const [telefon, setTelefon] = useState('');
  const [sifre, setSifre] = useState('');
  const [sifre2, setSifre2] = useState('');
  const [eposta, setEposta] = useState('');
  const [kvkk, setKvkk] = useState(false);
  const [kosullar, setKosullar] = useState(false);
  const [duyuru, setDuyuru] = useState(false);
  const [hata, setHata] = useState('');
  const [alanHatalari, setAlanHatalari] = useState<Record<string, string[]>>({});
  const [bekliyor, setBekliyor] = useState(false);

  // Mahalle seçilince hizmet alanı sorulur; listesiz ilçede (ad yazılan) sorulacak kayıt yok.
  useEffect(() => {
    setHizmet(null);
    if (!secim.mahalle) return;
    let iptal = false;
    api.hizmetAlani(secim.mahalle.id).then((b) => { if (!iptal) setHizmet(b); }).catch(() => {});
    return () => { iptal = true; };
  }, [secim.mahalle]);

  const sifreUyusmuyor = sifre2.length > 0 && sifre !== sifre2;
  const gonderilebilir = secimTamam(secim) && adSoyad.trim() && telefon.length === 10
    && sifre.length > 0 && sifre === sifre2 && kvkk && kosullar && !bekliyor;

  const gonder = async () => {
    if (!gonderilebilir) return;
    setBekliyor(true);
    setHata('');
    setAlanHatalari({});
    try {
      await kayitOl({
        telefon, ad_soyad: adSoyad.trim(), sifre, eposta: eposta.trim(),
        kvkk_onayi: kvkk, kosullar_onayi: kosullar, duyuru_izni: duyuru,
      });
      // Başarılıysa kök düzen (Stack.Protected) kendiliğinden vitrine geçirir.
    } catch (e) {
      if (e instanceof ApiHatasi) {
        setHata(e.message);
        setAlanHatalari(e.alanlar);
      } else {
        setHata('Beklenmeyen bir sorun oldu.');
      }
      setBekliyor(false);
    }
  };

  const alanHatasi = (ad: string) =>
    alanHatalari[ad]?.length ? <Text style={st.alanHata}>{alanHatalari[ad].join(' ')}</Text> : null;
  const ac = (yol: string) => Linking.openURL(SITE + yol);

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik="Üye olun" />
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={{ padding: 16, paddingBottom: 32 + alt }} keyboardShouldPersistTaps="handled">
          <Text style={st.bolum}>MAHALLENİZ</Text>
          <Text style={st.aciklama}>Kuryemizin mahallenize gelip gelmediğini hemen söyleyelim.</Text>
          <MahalleSecici secim={secim} degisti={setSecim} />
          {hizmet ? <HizmetKutusu bilgi={hizmet} mahalleTalebi={() => router.push('/mahallem')} /> : null}

          <Text style={st.bolum}>BİLGİLERİNİZ</Text>
          <Text style={st.etiket}>Ad soyad</Text>
          <TextInput style={st.girdi} value={adSoyad} onChangeText={setAdSoyad} autoComplete="name" textContentType="name" />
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
              autoComplete="tel"
              maxLength={10}
            />
          </View>
          <Text style={st.ipucu}>Numaranız hesabınızdır; girişte bunu yazacaksınız.</Text>
          {alanHatasi('telefon')}

          <Text style={st.etiket}>Şifre</Text>
          <TextInput style={st.girdi} value={sifre} onChangeText={setSifre} secureTextEntry autoComplete="new-password" textContentType="newPassword" />
          {alanHatasi('sifre')}
          <Text style={st.etiket}>Şifre (tekrar)</Text>
          <TextInput style={st.girdi} value={sifre2} onChangeText={setSifre2} secureTextEntry autoComplete="new-password" />
          {sifreUyusmuyor ? <Text style={st.alanHata}>İki şifre aynı değil.</Text> : null}

          <Text style={st.etiket}>E-posta (isteğe bağlı)</Text>
          <TextInput style={st.girdi} value={eposta} onChangeText={setEposta} keyboardType="email-address"
            autoCapitalize="none" autoComplete="email" />
          {alanHatasi('eposta')}

          <View style={{ marginTop: 14 }}>
            <OnayKutusu secili={kvkk} onPress={() => setKvkk(!kvkk)}>
              <Text style={st.onayYazi}>
                <Text style={st.onayBag} onPress={() => ac('aydinlatma-metni/')}>Aydınlatma metnini</Text> okudum, kişisel verilerimin işlenmesini kabul ediyorum.
              </Text>
            </OnayKutusu>
            {alanHatasi('kvkk_onayi')}
            <OnayKutusu secili={kosullar} onPress={() => setKosullar(!kosullar)}>
              <Text style={st.onayYazi}>
                <Text style={st.onayBag} onPress={() => ac('kullanim-kosullari/')}>Üyelik ve Kullanım Koşulları</Text>'nı okudum, kabul ediyorum.
              </Text>
            </OnayKutusu>
            {alanHatasi('kosullar_onayi')}
            <OnayKutusu secili={duyuru} onPress={() => setDuyuru(!duyuru)}>
              <Text style={st.onayYazi}>Kampanya ve indirim bildirimleri almak istiyorum (isteğe bağlı).</Text>
            </OnayKutusu>
          </View>

          {hata ? <Text style={st.hata}>{hata}</Text> : null}
          <Dugme yazi="Üye ol" onPress={gonder} kapali={!gonderilebilir} bekliyor={bekliyor} style={{ marginTop: 16 }} />
        </ScrollView>
      </KeyboardAvoidingView>
    </View>
  );
}

const st = StyleSheet.create({
  bolum: { fontFamily: yazi.govdeKalin, fontSize: 12, letterSpacing: 1.2, color: renk.gri, marginTop: 14, marginBottom: 4 },
  aciklama: { fontFamily: yazi.govde, fontSize: 14, color: renk.gri, lineHeight: 20 },
  etiket: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.koyu, marginTop: 12, marginBottom: 6 },
  girdi: {
    minHeight: 52, backgroundColor: renk.beyaz, borderWidth: 1, borderColor: renk.cizgi, borderRadius: kose.kart,
    paddingHorizontal: 14, fontFamily: yazi.govde, fontSize: 16, color: renk.koyu,
  },
  onek: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.gri, marginRight: 8 },
  ipucu: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri, marginTop: 4 },
  alanHata: { fontFamily: yazi.govdeKalin, fontSize: 13, color: renk.hata, marginTop: 4 },
  hata: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.hata, marginTop: 12, lineHeight: 20 },
  bilgi: { marginTop: 12, padding: 14, borderRadius: kose.kart },
  bilgiBaslik: { fontFamily: yazi.govdeKalin, fontSize: 15 },
  bilgiYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, marginTop: 4, lineHeight: 20 },
  bag: { minHeight: DOKUNMA, justifyContent: 'center' },
  bagYazi: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.bostan, textDecorationLine: 'underline' },
  onayYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, lineHeight: 20 },
  onayBag: { fontFamily: yazi.govdeKalin, color: renk.bostan, textDecorationLine: 'underline' },
});
