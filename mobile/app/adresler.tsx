// Adreslerim: liste (varsayılan işaretli), varsayılan yap, sil, düzenle, yeni ekle.
// Silme sunucuda kapatmadır (hesaplar/islemler.adres_kapat): eski siparişlerin adresi bozulmaz.

import { useCallback, useState } from 'react';
import { Alert, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiHatasi } from '../api/istemci';
import type { Adres } from '../api/turler';
import { Dugme, HataEkrani, IskeletKutu, UstCubuk } from '../bilesenler/ortak';
import { DOKUNMA, kose, renk, yazi } from '../tema';

const hataMetni = (e: unknown) => (e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.');

function AdresKarti({ adres, kilitli, varsayilanYap, sil, duzenle }: {
  adres: Adres; kilitli: boolean; varsayilanYap: () => void; sil: () => void; duzenle: () => void;
}) {
  const satir = [adres.acik_adres, adres.bina_no && `No: ${adres.bina_no}`, adres.kat && `Kat: ${adres.kat}`,
    adres.daire && `Daire: ${adres.daire}`].filter(Boolean).join(' · ');
  return (
    <View style={[st.kart, adres.varsayilan && { borderColor: renk.bostan, borderWidth: 1.5 }]}>
      <Pressable onPress={duzenle} accessibilityRole="button" accessibilityLabel={`${adres.baslik} adresini düzenle`}>
        <View style={{ flexDirection: 'row', alignItems: 'center' }}>
          <Text style={st.kartBaslik}>{adres.baslik}</Text>
          {adres.varsayilan ? (
            <View style={st.rozet}><Text style={st.rozetYazi}>Varsayılan</Text></View>
          ) : null}
        </View>
        <Text style={st.adres}>{satir}</Text>
        <Text style={st.adres}>{adres.mahalle.ad} Mahallesi, {adres.ilce} / {adres.il}</Text>
        {adres.yerel_teslimat_var ? (
          <Text style={[st.durum, { color: renk.bostan }]}>Teslim günü: {adres.teslim_gunleri}</Text>
        ) : (
          <Text style={[st.durum, { color: renk.harman }]}>Bu mahalleye kuryemiz henüz gitmiyor.</Text>
        )}
      </Pressable>
      <View style={st.islemler}>
        <Pressable style={st.islem} onPress={duzenle} disabled={kilitli}>
          <Text style={st.islemYazi}>Düzenle</Text>
        </Pressable>
        {!adres.varsayilan ? (
          <Pressable style={st.islem} onPress={varsayilanYap} disabled={kilitli}>
            <Text style={st.islemYazi}>Varsayılan yap</Text>
          </Pressable>
        ) : null}
        <Pressable style={st.islem} onPress={sil} disabled={kilitli}>
          <Text style={[st.islemYazi, { color: renk.hata }]}>Sil</Text>
        </Pressable>
      </View>
    </View>
  );
}

export default function AdreslerimEkrani() {
  const router = useRouter();
  const alt = useSafeAreaInsets().bottom;
  const [adresler, setAdresler] = useState<Adres[] | null>(null);
  const [hata, setHata] = useState('');
  const [islemHatasi, setIslemHatasi] = useState('');
  const [kilitli, setKilitli] = useState(false);
  const [yenileniyor, setYenileniyor] = useState(false);

  const yukle = useCallback(async () => {
    try {
      setAdresler((await api.adresler()).adresler);
      setHata('');
    } catch (e) {
      setHata(hataMetni(e));
    }
  }, []);
  useFocusEffect(useCallback(() => { yukle(); }, [yukle]));

  const islem = async (is: () => Promise<unknown>) => {
    setKilitli(true);
    setIslemHatasi('');
    try {
      await is();
      await yukle();
    } catch (e) {
      setIslemHatasi(hataMetni(e));
    } finally {
      setKilitli(false);
    }
  };

  const silOnay = (adres: Adres) =>
    Alert.alert('Adres silinsin mi?', `“${adres.baslik}” listeden kalkar. Verdiğiniz siparişler etkilenmez.`, [
      { text: 'Vazgeç', style: 'cancel' },
      { text: 'Sil', style: 'destructive', onPress: () => islem(() => api.adresSil(adres.id)) },
    ]);

  if (hata && !adresler) {
    return (
      <View style={{ flex: 1 }}>
        <UstCubuk baslik="Adreslerim" />
        <HataEkrani mesaj={hata} tekrar={yukle} />
      </View>
    );
  }

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik="Adreslerim" />
      <ScrollView
        contentContainerStyle={{ padding: 16, paddingBottom: 24 + alt }}
        refreshControl={<RefreshControl refreshing={yenileniyor} onRefresh={async () => {
          setYenileniyor(true); await yukle(); setYenileniyor(false);
        }} />}
      >
        {adresler === null ? (
          <><IskeletKutu h={130} /><IskeletKutu h={130} /></>
        ) : adresler.length === 0 ? (
          <Text style={st.bos}>Henüz adresiniz yok. Teslim günü adresinizin mahallesinden gelir.</Text>
        ) : (
          adresler.map((a) => (
            <AdresKarti
              key={a.id}
              adres={a}
              kilitli={kilitli}
              duzenle={() => router.push({ pathname: '/adres/[id]', params: { id: String(a.id) } })}
              varsayilanYap={() => islem(() => api.adresVarsayilan(a.id))}
              sil={() => silOnay(a)}
            />
          ))
        )}
        {islemHatasi ? <Text style={st.hata}>{islemHatasi}</Text> : null}
        <Dugme yazi="Yeni adres ekle" onPress={() => router.push({ pathname: '/adres/[id]', params: { id: 'yeni' } })} style={{ marginTop: 8 }} />
      </ScrollView>
    </View>
  );
}

const st = StyleSheet.create({
  kart: {
    backgroundColor: renk.beyaz, borderRadius: kose.kart, borderWidth: 1, borderColor: renk.cizgi,
    padding: 14, paddingBottom: 4, marginBottom: 12,
  },
  kartBaslik: { fontFamily: yazi.baslik, fontSize: 18, color: renk.koyu },
  rozet: { marginLeft: 8, backgroundColor: renk.yesilZemin, borderRadius: kose.hap, paddingHorizontal: 8, paddingVertical: 3 },
  rozetYazi: { fontFamily: yazi.govdeKalin, fontSize: 11, color: renk.bostan },
  adres: { fontFamily: yazi.govde, fontSize: 15, color: renk.koyu, marginTop: 4, lineHeight: 21 },
  durum: { fontFamily: yazi.govdeKalin, fontSize: 13, marginTop: 6 },
  islemler: { flexDirection: 'row', marginTop: 4, gap: 4 },
  islem: { minHeight: DOKUNMA, justifyContent: 'center', paddingHorizontal: 8 },
  islemYazi: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.bostan },
  bos: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri, lineHeight: 22, marginBottom: 12 },
  hata: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.hata, marginBottom: 8 },
});
