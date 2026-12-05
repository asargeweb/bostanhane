// Kurye · Bugün: en üstte "Dünden kalanlar" (boşsa hiç görünmez), altında bugünün mahalleleri
// güzergâh sırasıyla. Web'deki /kurye/ ekranının aynısı (GET /kurye/bugun/).

import { useCallback, useState } from 'react';
import { Pressable, RefreshControl, ScrollView, Text, View } from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../../../api/istemci';
import type { KuryeBugun } from '../../../api/turler';
import { Ileri } from '../../../bilesenler/ikonlar';
import { DurakKarti, hataMetni, st } from '../../../bilesenler/kurye';
import { HataEkrani, IskeletKutu } from '../../../bilesenler/ortak';
import { renk } from '../../../tema';
import { tarihYaz } from '../../../yardimci';

export default function KuryeBugunEkrani() {
  const router = useRouter();
  const ust = useSafeAreaInsets().top;
  const [veri, setVeri] = useState<KuryeBugun | null>(null);
  const [hata, setHata] = useState('');
  const [yenileniyor, setYenileniyor] = useState(false);

  const yukle = useCallback(async () => {
    try {
      setVeri(await api.kuryeBugun());
      setHata('');
    } catch (e) {
      setHata(hataMetni(e));
    }
  }, []);
  useFocusEffect(useCallback(() => { yukle(); }, [yukle]));

  if (hata && !veri) return <View style={{ flex: 1, paddingTop: ust }}><HataEkrani mesaj={hata} tekrar={yukle} /></View>;

  return (
    <ScrollView
      contentContainerStyle={{ paddingTop: ust + 8, paddingHorizontal: 14, paddingBottom: 24 }}
      refreshControl={<RefreshControl refreshing={yenileniyor} onRefresh={async () => {
        setYenileniyor(true); await yukle(); setYenileniyor(false);
      }} />}
    >
      <Text style={st.baslik}>Bugün{veri ? ` · ${tarihYaz(veri.tarih)}` : ''}</Text>
      <Text style={st.aciklama}>Mahalleler güzergâh sırasıyla.</Text>
      {hata ? <Text style={st.hata}>{hata}</Text> : null}

      {!veri ? (
        <><IskeletKutu h={76} /><IskeletKutu h={76} /></>
      ) : (
        <>
          {veri.dunden_kalanlar.length > 0 ? (
            <>
              <Text style={st.bolum}>DÜNDEN KALANLAR</Text>
              {veri.dunden_kalanlar.map((d) => (
                <DurakKarti key={d.numara} durak={d}
                  altYazi={`${d.mahalle}${d.teslim_tarihi ? ` · ${tarihYaz(d.teslim_tarihi)} teslimatı` : ''}`} />
              ))}
              <Text style={st.bolum}>BUGÜN</Text>
            </>
          ) : null}

          {veri.rotalar.length === 0 ? (
            <View style={st.bos}><Text style={st.bosYazi}>Bugün teslimat yok.</Text></View>
          ) : (
            veri.rotalar.map((r, i) => {
              const bitti = !r.bekleyen && !r.toplanmadi;
              return (
                <Pressable key={r.takvim_id} style={[st.kart, bitti && { opacity: 0.55 }]}
                  onPress={() => router.push({ pathname: '/kurye/rota/[id]', params: { id: String(r.takvim_id) } })}>
                  <View style={st.sira}><Text style={st.siraYazi}>{i + 1}</Text></View>
                  <View style={{ flex: 1 }}>
                    <Text style={st.ad}>{r.mahalle}</Text>
                    <Text style={[st.alt, !r.kurye && { color: '#8A5A12' }]}>{r.kurye ?? 'Kimseye atanmadı'}</Text>
                    <Text style={st.alt}>
                      {r.bekleyen ?? 0} paket bekliyor
                      {r.teslim_edilen ? ` · ${r.teslim_edilen} teslim edildi` : ''}
                      {r.toplanmadi ? ` · ${r.toplanmadi} henüz paketlenmedi` : ''}
                    </Text>
                  </View>
                  <Ileri renk={renk.acikGri} />
                </Pressable>
              );
            })
          )}
        </>
      )}
    </ScrollView>
  );
}
