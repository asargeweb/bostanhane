// Siparişlerim: en yenisi üstte, her satır detaya gider.

import { useCallback, useState } from 'react';
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiHatasi } from '../../api/istemci';
import type { SiparisOzet } from '../../api/turler';
import { Ileri } from '../../bilesenler/ikonlar';
import { Dugme, HataEkrani, IskeletKutu } from '../../bilesenler/ortak';
import { kose, renk, yazi } from '../../tema';
import { paraYaz, tarihYaz } from '../../yardimci';

const KAPALI = new Set(['teslim_edildi', 'iptal', 'teslim_edilemedi']);

// Durumun rengi: bitenler soluk, iptal kırmızı, sürenler yeşil.
function durumRengi(durum: string) {
  if (durum === 'iptal' || durum === 'teslim_edilemedi') return renk.hata;
  if (durum === 'teslim_edildi') return renk.gri;
  return renk.bostan;
}

export default function SiparislerEkrani() {
  const router = useRouter();
  const ust = useSafeAreaInsets().top;
  const [liste, setListe] = useState<SiparisOzet[] | null>(null);
  const [hata, setHata] = useState('');
  const [yenileniyor, setYenileniyor] = useState(false);

  const yukle = useCallback(async () => {
    try {
      setListe(await api.siparisler());
      setHata('');
    } catch (e) {
      setHata(e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.');
    }
  }, []);

  useFocusEffect(useCallback(() => { yukle(); }, [yukle]));

  if (!liste) {
    return (
      <View style={{ flex: 1, paddingTop: ust }}>
        {hata ? <HataEkrani mesaj={hata} tekrar={yukle} /> : (
          <View style={{ padding: 16 }}>
            <IskeletKutu h={34} w="50%" />
            {[0, 1, 2, 3].map((i) => <IskeletKutu key={i} h={84} />)}
          </View>
        )}
      </View>
    );
  }

  // Açık siparişler üstte; teslim edilen, iptal olan ve teslim edilemeyenler "Geçmiş siparişler"de.
  const acik = liste.filter((sp) => !KAPALI.has(sp.durum));
  const gecmis = liste.filter((sp) => KAPALI.has(sp.durum));
  const kart = (sp: SiparisOzet) => (
    <Pressable key={sp.numara} style={({ pressed }) => [st.kart, pressed && { opacity: 0.85 }]}
      onPress={() => router.push({ pathname: '/siparis/[numara]', params: { numara: sp.numara } })}>
      <View style={{ flex: 1 }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: 6 }}>
          <Text style={st.numara}>{sp.numara}</Text>
          {sp.deneme ? <Text style={st.deneme}>DENEME</Text> : null}
        </View>
        <Text style={[st.durum, { color: durumRengi(sp.durum) }]}>{sp.durum_metni}</Text>
        <Text style={st.alt}>
          {sp.teslim_tarihi ? `Teslim ${tarihYaz(sp.teslim_tarihi)} · ` : ''}{sp.kalem_sayisi} ürün · {paraYaz(sp.toplam)}
        </Text>
      </View>
      <Ileri renk={renk.acikGri} />
    </Pressable>
  );

  return (
    <ScrollView
      contentContainerStyle={{ paddingTop: ust + 8, paddingHorizontal: 16, paddingBottom: 24 }}
      refreshControl={<RefreshControl refreshing={yenileniyor} tintColor={renk.bostan}
        onRefresh={async () => { setYenileniyor(true); await yukle(); setYenileniyor(false); }} />}
    >
      <Text style={st.baslik}>Siparişlerim</Text>
      {liste.length === 0 ? (
        <View style={st.bos}>
          <Text style={st.bosYazi}>Henüz siparişiniz yok.</Text>
          <Dugme yazi="Tezgâha git" onPress={() => router.navigate('/')} style={{ marginTop: 16, alignSelf: 'stretch' }} />
        </View>
      ) : (
        <>
          {acik.map(kart)}
          {gecmis.length ? <Text style={st.bolum}>Geçmiş siparişler</Text> : null}
          {gecmis.map(kart)}
        </>
      )}
    </ScrollView>
  );
}

const st = StyleSheet.create({
  baslik: { fontFamily: yazi.baslik, fontSize: 28, color: renk.koyu, marginBottom: 12 },
  bolum: { fontFamily: yazi.govdeKalin, fontSize: 13, letterSpacing: 0.5, color: renk.gri, marginTop: 18, marginBottom: 8 },
  bos: { alignItems: 'center', paddingVertical: 40 },
  bosYazi: { fontFamily: yazi.govde, fontSize: 16, color: renk.gri },
  kart: {
    flexDirection: 'row', alignItems: 'center', minHeight: 76, backgroundColor: renk.beyaz,
    borderRadius: kose.kart, borderWidth: 1, borderColor: renk.cizgi, padding: 14, marginBottom: 10,
  },
  numara: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.koyu },
  deneme: {
    fontFamily: yazi.govdeKalin, fontSize: 10.5, color: renk.harman, backgroundColor: renk.sariZemin,
    borderRadius: kose.hap, paddingHorizontal: 8, paddingVertical: 2, overflow: 'hidden',
  },
  durum: { fontFamily: yazi.baslik, fontSize: 17, marginTop: 4 },
  alt: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri, marginTop: 2 },
});
