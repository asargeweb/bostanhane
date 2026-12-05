// Bilgilerim: ad soyad ve e-posta düzeltme (PATCH /ben/). Telefon hesabın kimliği; burada değişmez.
// Kural sunucuda: hesaplar/islemler.bilgileri_guncelle (web Hesabım da onu çağırıyor).

import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { api, ApiHatasi } from '../api/istemci';
import { FormKaydirma, Girdi, st as fst, useSiradakiler } from '../bilesenler/form';
import { Dugme, IskeletKutu, UstCubuk } from '../bilesenler/ortak';
import { telefonYaz } from '../yardimci';

export default function BilgilerimEkrani() {
  const router = useRouter();
  const [yuklendi, setYuklendi] = useState(false);
  const [telefon, setTelefon] = useState('');
  const [adSoyad, setAdSoyad] = useState('');
  const [eposta, setEposta] = useState('');
  const [hata, setHata] = useState('');
  const [alanHatalari, setAlanHatalari] = useState<Record<string, string[]>>({});
  const [bekliyor, setBekliyor] = useState(false);
  const s = useSiradakiler(2);

  useEffect(() => {
    api.ben().then((u) => {
      setTelefon(u.telefon);
      setAdSoyad(u.ad_soyad);
      setEposta(u.eposta);
      setYuklendi(true);
    }).catch((e) => setHata(e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.'));
  }, []);

  const kaydet = async () => {
    if (!adSoyad.trim() || bekliyor) return;
    setBekliyor(true);
    setHata('');
    setAlanHatalari({});
    try {
      await api.benGuncelle({ ad_soyad: adSoyad.trim(), eposta: eposta.trim() });
      router.back();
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

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik="Bilgilerim" />
      <FormKaydirma>
        {!yuklendi ? (
          hata ? <Text style={fst.hata}>{hata}</Text> : <><IskeletKutu h={52} /><IskeletKutu h={52} /></>
        ) : (
          <>
            <Girdi ref={s.ref(0)} etiket="Ad soyad" value={adSoyad} onChangeText={setAdSoyad} autoComplete="name"
              autoCapitalize="words" onSubmitEditing={s.sonraki(0)} hata={alanHatalari.ad_soyad} />
            <Girdi ref={s.ref(1)} etiket="E-posta (isteğe bağlı)" value={eposta} onChangeText={setEposta}
              keyboardType="email-address" autoCapitalize="none" autoComplete="email" returnKeyType="done"
              onSubmitEditing={kaydet} hata={alanHatalari.eposta} />
            <Girdi etiket="Telefon" value={telefonYaz(telefon)} editable={false}
              ipucu="Telefon numaranız hesabınızdır, değiştirilemez." style={{ opacity: 0.6 }} />
            {hata ? <Text style={fst.hata}>{hata}</Text> : null}
            <Dugme yazi="Kaydet" onPress={kaydet} kapali={!adSoyad.trim()} bekliyor={bekliyor} style={{ marginTop: 18 }} />
          </>
        )}
      </FormKaydirma>
    </View>
  );
}
