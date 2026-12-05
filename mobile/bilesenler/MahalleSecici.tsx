// İl → ilçe → mahalle seçimi. Listeler sunucudan (GET /cografya/); varsayılan Konya / Beyşehir (pilot).
// Mahallesi yüklü olmayan ilçede liste yerine ad yazılır (web'deki formla aynı kural).

import { useEffect, useMemo, useState } from 'react';
import { FlatList, Modal, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../api/istemci';
import type { Secenek } from '../api/turler';
import { DOKUNMA, kose, renk, yazi } from '../tema';
import { Ileri } from './ikonlar';
import { UstCubukKapat } from './ortak';

export type MahalleSecimi = {
  il: Secenek | null;
  ilce: Secenek | null;
  mahalle: Secenek | null;
  mahalleAdi: string;        // ilçenin mahalle listesi yoksa
  listeVar: boolean;         // ilçenin mahalle listesi var mı
};

export const BOS_SECIM: MahalleSecimi = { il: null, ilce: null, mahalle: null, mahalleAdi: '', listeVar: true };

/** Seçim tamam mı: listeli ilçede mahalle seçilmiş, listesizde ad yazılmış olmalı. */
export function secimTamam(s: MahalleSecimi) {
  return !!(s.il && s.ilce && (s.listeVar ? s.mahalle : s.mahalleAdi.trim()));
}

function ListeModali({ acik, baslik, secenekler, sec, kapat }: {
  acik: boolean; baslik: string; secenekler: Secenek[]; sec: (s: Secenek) => void; kapat: () => void;
}) {
  const alt = useSafeAreaInsets().bottom;
  const [arama, setArama] = useState('');
  const gorunen = useMemo(() => {
    const a = arama.trim().toLocaleLowerCase('tr-TR');
    return a ? secenekler.filter((s) => s.ad.toLocaleLowerCase('tr-TR').includes(a)) : secenekler;
  }, [arama, secenekler]);
  return (
    <Modal visible={acik} animationType="slide" onRequestClose={kapat}>
      <View style={{ flex: 1, backgroundColor: renk.krem }}>
        <UstCubukKapat baslik={baslik} kapat={kapat} />
        <TextInput
          style={st.arama}
          value={arama}
          onChangeText={setArama}
          placeholder="Ara"
          placeholderTextColor={renk.acikGri}
          returnKeyType="search"
          autoCorrect={false}
        />
        <FlatList
          keyboardDismissMode="on-drag"
          data={gorunen}
          keyExtractor={(s) => String(s.id)}
          keyboardShouldPersistTaps="handled"
          contentContainerStyle={{ paddingBottom: 16 + alt }}
          renderItem={({ item }) => (
            <Pressable style={st.satir} onPress={() => { setArama(''); sec(item); }}>
              <Text style={st.satirYazi}>{item.ad}</Text>
            </Pressable>
          )}
          ListEmptyComponent={<Text style={st.bos}>Sonuç yok.</Text>}
        />
      </View>
    </Modal>
  );
}

function Alan({ etiket, deger, yerTutucu, onPress, kapali }: {
  etiket: string; deger?: string; yerTutucu: string; onPress: () => void; kapali?: boolean;
}) {
  return (
    <>
      <Text style={st.etiket}>{etiket}</Text>
      <Pressable style={[st.alan, kapali && { opacity: 0.5 }]} onPress={onPress} disabled={kapali}>
        <Text style={[st.alanYazi, !deger && { color: renk.acikGri }]}>{deger || yerTutucu}</Text>
        <Ileri renk={renk.acikGri} />
      </Pressable>
    </>
  );
}

export default function MahalleSecici({ secim, degisti }: {
  secim: MahalleSecimi; degisti: (s: MahalleSecimi) => void;
}) {
  const [iller, setIller] = useState<Secenek[]>([]);
  const [ilceler, setIlceler] = useState<Secenek[]>([]);
  const [mahalleler, setMahalleler] = useState<Secenek[]>([]);
  const [acik, setAcik] = useState<'il' | 'ilce' | 'mahalle' | null>(null);
  const [hata, setHata] = useState('');

  // İlk açılış: iller; seçim boşsa pilot ilçe (Konya / Beyşehir) önden seçilir.
  // Seçim dolu geldiyse (adres düzenleme, kayıtta seçilen mahalle) o il ve ilçenin listeleri yüklenir.
  useEffect(() => {
    (async () => {
      try {
        const { iller: il = [] } = await api.cografya();
        setIller(il);
        if (secim.il) {
          const { ilceler: ic = [] } = await api.cografya({ il: secim.il.id });
          setIlceler(ic);
          if (secim.ilce) {
            const { mahalleler: m = [] } = await api.cografya({ ilce: secim.ilce.id });
            setMahalleler(m);
          }
        } else {
          const konya = il.find((i) => i.ad === 'Konya');
          if (konya) {
            const { ilceler: ic = [] } = await api.cografya({ il: konya.id });
            setIlceler(ic);
            const bey = ic.find((i) => i.ad === 'Beyşehir');
            if (bey) {
              const { mahalleler: m = [] } = await api.cografya({ ilce: bey.id });
              setMahalleler(m);
              degisti({ ...BOS_SECIM, il: konya, ilce: bey, listeVar: m.length > 0 });
            } else {
              degisti({ ...BOS_SECIM, il: konya });
            }
          }
        }
      } catch {
        setHata('Liste yüklenemedi. İnternet bağlantınızı kontrol edin.');
      }
    })();
    // Yalnızca ilk açılışta.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const ilSec = async (il: Secenek) => {
    setAcik(null);
    degisti({ ...BOS_SECIM, il });
    setIlceler([]);
    setMahalleler([]);
    const { ilceler: ic = [] } = await api.cografya({ il: il.id }).catch(() => ({ ilceler: [] }));
    setIlceler(ic);
  };

  const ilceSec = async (ilce: Secenek) => {
    setAcik(null);
    setMahalleler([]);
    const { mahalleler: m = [] } = await api.cografya({ ilce: ilce.id }).catch(() => ({ mahalleler: [] }));
    setMahalleler(m);
    degisti({ ...BOS_SECIM, il: secim.il, ilce, listeVar: m.length > 0 });
  };

  return (
    <View>
      {hata ? <Text style={st.hata}>{hata}</Text> : null}
      <Alan etiket="İl" deger={secim.il?.ad} yerTutucu="İl seçin" onPress={() => setAcik('il')} kapali={!iller.length} />
      <Alan etiket="İlçe" deger={secim.ilce?.ad} yerTutucu="İlçe seçin" onPress={() => setAcik('ilce')} kapali={!secim.il || !ilceler.length} />
      {secim.ilce && !secim.listeVar ? (
        <>
          <Text style={st.etiket}>Mahalleniz</Text>
          <TextInput
            style={st.alan}
            value={secim.mahalleAdi}
            onChangeText={(t) => degisti({ ...secim, mahalleAdi: t.slice(0, 80) })}
            placeholder="Örnek: Kızılay"
            placeholderTextColor={renk.acikGri}
          />
        </>
      ) : (
        <Alan etiket="Mahalle" deger={secim.mahalle?.ad} yerTutucu="Mahalle seçin"
          onPress={() => setAcik('mahalle')} kapali={!secim.ilce || !mahalleler.length} />
      )}

      <ListeModali acik={acik === 'il'} baslik="İl seçin" secenekler={iller} sec={ilSec} kapat={() => setAcik(null)} />
      <ListeModali acik={acik === 'ilce'} baslik="İlçe seçin" secenekler={ilceler} sec={ilceSec} kapat={() => setAcik(null)} />
      <ListeModali acik={acik === 'mahalle'} baslik="Mahalle seçin" secenekler={mahalleler}
        sec={(m) => { setAcik(null); degisti({ ...secim, mahalle: m }); }} kapat={() => setAcik(null)} />
    </View>
  );
}

const st = StyleSheet.create({
  etiket: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.koyu, marginTop: 12, marginBottom: 6 },
  alan: {
    flexDirection: 'row', alignItems: 'center', minHeight: 52, backgroundColor: renk.beyaz,
    borderWidth: 1, borderColor: renk.cizgi, borderRadius: kose.kart, paddingHorizontal: 14,
    fontFamily: yazi.govde, fontSize: 16, color: renk.koyu,
  },
  alanYazi: { flex: 1, fontFamily: yazi.govde, fontSize: 16, color: renk.koyu },
  arama: {
    margin: 16, minHeight: DOKUNMA, backgroundColor: renk.beyaz, borderWidth: 1, borderColor: renk.cizgi,
    borderRadius: kose.hap, paddingHorizontal: 16, fontFamily: yazi.govde, fontSize: 16, color: renk.koyu,
  },
  satir: {
    minHeight: 52, justifyContent: 'center', paddingHorizontal: 20,
    borderBottomWidth: 1, borderBottomColor: renk.cizgi,
  },
  satirYazi: { fontFamily: yazi.govde, fontSize: 16, color: renk.koyu },
  bos: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri, padding: 20 },
  hata: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.hata, marginTop: 8 },
});
