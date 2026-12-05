// Kurye · Rota: günün durakları sistem sırasıyla (lojistik/islemler.duraklari_sirala — web de aynısı):
// en yakın durak önce, "2. deneme"ler sonda, teslim edilenler en sonda. Her durakta yol tarifi ve telefon.

import { useCallback, useState } from 'react';
import { RefreshControl, ScrollView, Text, View } from 'react-native';
import { useFocusEffect, useLocalSearchParams } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../../../api/istemci';
import type { KuryeRota } from '../../../api/turler';
import { DurakKarti, hataMetni, st } from '../../../bilesenler/kurye';
import { Dugme, HataEkrani, IskeletKutu, UstCubuk } from '../../../bilesenler/ortak';
import { tarihYaz } from '../../../yardimci';

export default function KuryeRotaEkrani() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const alt = useSafeAreaInsets().bottom;
  const [rota, setRota] = useState<KuryeRota | null>(null);
  const [hata, setHata] = useState('');
  const [islemHatasi, setIslemHatasi] = useState('');
  const [mesaj, setMesaj] = useState('');
  const [bekliyor, setBekliyor] = useState(false);
  const [yenileniyor, setYenileniyor] = useState(false);

  const yukle = useCallback(async () => {
    try {
      setRota(await api.kuryeRota(Number(id)));
      setHata('');
    } catch (e) {
      setHata(hataMetni(e));
    }
  }, [id]);
  useFocusEffect(useCallback(() => { yukle(); }, [yukle]));

  const yolaCik = async () => {
    setBekliyor(true);
    setIslemHatasi('');
    try {
      const { yola_cikan } = await api.kuryeYolaCik(Number(id));
      setMesaj(`${yola_cikan} sipariş yola çıktı, müşterilere haber verildi.`);
      await yukle();
    } catch (e) {
      setIslemHatasi(hataMetni(e));
    } finally {
      setBekliyor(false);
    }
  };

  const baslik = rota ? rota.mahalle : 'Rota';
  if (hata && !rota) {
    return <View style={{ flex: 1 }}><UstCubuk baslik={baslik} /><HataEkrani mesaj={hata} tekrar={yukle} /></View>;
  }

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik={baslik} />
      <ScrollView
        contentContainerStyle={{ padding: 14, paddingBottom: 24 + alt }}
        refreshControl={<RefreshControl refreshing={yenileniyor} onRefresh={async () => {
          setYenileniyor(true); await yukle(); setYenileniyor(false);
        }} />}
      >
        {!rota ? (
          <><IskeletKutu h={120} /><IskeletKutu h={120} /></>
        ) : (
          <>
            <Text style={st.aciklama}>
              {tarihYaz(rota.tarih)} · {rota.duraklar.length} durak
              {rota.sira_kaynagi === 'koordinat' ? ' · en yakın durak önce' : ''}
            </Text>
            {mesaj ? <Text style={[st.aciklama, { color: '#2E6B2A' }]}>{mesaj}</Text> : null}
            {islemHatasi ? <Text style={st.hata}>{islemHatasi}</Text> : null}
            {rota.yola_cikacak > 0 ? (
              <Dugme yazi={`Yola çıktım (${rota.yola_cikacak} paket)`} onPress={yolaCik} bekliyor={bekliyor}
                style={{ marginBottom: 12 }} />
            ) : null}
            {rota.duraklar.length === 0 ? (
              <View style={st.bos}><Text style={st.bosYazi}>Bu rotada paket yok.</Text></View>
            ) : (
              rota.duraklar.map((d, i) => <DurakKarti key={d.numara} durak={d} sira={i + 1} islemli />)
            )}
          </>
        )}
      </ScrollView>
    </View>
  );
}
