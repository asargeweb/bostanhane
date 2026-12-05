// Adres ekle / düzenle (?id= ile düzenleme). İl · ilçe · mahalle (GET /cografya/), sokak, bina, kat,
// daire, adres adı. Mahalle seçilince kuryenin gelip gelmediği hemen yazar (Üye ol'daki kutunun aynısı).
// Yeni adreste kayıtta seçilen mahalle önden seçili gelir. Kural sunucuda: hesaplar/islemler.adres_kaydet.

import { useEffect, useState } from 'react';
import {
  Alert, KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, TextInput, View,
} from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiHatasi, kayitMahallesiOku, kayitMahallesiSil } from '../api/istemci';
import type { HizmetAlani } from '../api/turler';
import HizmetKutusu from '../bilesenler/HizmetKutusu';
import MahalleSecici, { BOS_SECIM } from '../bilesenler/MahalleSecici';
import type { MahalleSecimi } from '../bilesenler/MahalleSecici';
import { Dugme, HataEkrani, IskeletKutu, UstCubuk } from '../bilesenler/ortak';
import { kose, renk, yazi } from '../tema';

export default function AdresEkrani() {
  const router = useRouter();
  const alt = useSafeAreaInsets().bottom;
  const { id } = useLocalSearchParams<{ id?: string }>();
  const duzenleme = !!id;

  // Seçici ilk açılışta seçimi okur; o yüzden başlangıç seçimi belli olmadan çizilmez.
  const [hazir, setHazir] = useState(false);
  const [yuklemeHatasi, setYuklemeHatasi] = useState('');
  const [secim, setSecim] = useState<MahalleSecimi>(BOS_SECIM);
  const [hizmet, setHizmet] = useState<HizmetAlani | null>(null);
  const [baslik, setBaslik] = useState('');
  const [acikAdres, setAcikAdres] = useState('');
  const [binaNo, setBinaNo] = useState('');
  const [kat, setKat] = useState('');
  const [daire, setDaire] = useState('');
  const [tarif, setTarif] = useState('');
  const [hata, setHata] = useState('');
  const [alanHatalari, setAlanHatalari] = useState<Record<string, string[]>>({});
  const [bekliyor, setBekliyor] = useState(false);

  const yukle = async () => {
    setYuklemeHatasi('');
    try {
      const { adresler } = await api.adresler();
      if (duzenleme) {
        const a = adresler.find((x) => String(x.id) === id);
        if (!a) {
          setYuklemeHatasi('Adres bulunamadı.');
          return;
        }
        setSecim({ il: { id: a.il_id, ad: a.il }, ilce: { id: a.ilce_id, ad: a.ilce }, mahalle: a.mahalle,
          mahalleAdi: '', listeVar: true });
        setBaslik(a.baslik);
        setAcikAdres(a.acik_adres);
        setBinaNo(a.bina_no);
        setKat(a.kat);
        setDaire(a.daire);
        setTarif(a.tarif);
      } else {
        // İlk adres "Ev" önerilir; kayıtta mahalle seçildiyse o mahalle seçili açılır.
        if (adresler.length === 0) setBaslik('Ev');
        const kayittaki = await kayitMahallesiOku<MahalleSecimi>();
        if (kayittaki?.il && kayittaki.ilce && kayittaki.mahalle) setSecim({ ...kayittaki, listeVar: true });
      }
      setHazir(true);
    } catch (e) {
      setYuklemeHatasi(e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.');
    }
  };

  useEffect(() => {
    yukle();
    // Yalnızca ilk açılışta.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    setHizmet(null);
    if (!secim.mahalle) return;
    let iptal = false;
    api.hizmetAlani(secim.mahalle.id).then((b) => { if (!iptal) setHizmet(b); }).catch(() => {});
    return () => { iptal = true; };
  }, [secim.mahalle]);

  const gonderilebilir = !!(secim.il && secim.ilce && secim.mahalle && secim.listeVar)
    && baslik.trim().length > 0 && acikAdres.trim().length > 0 && !bekliyor;

  const kaydet = async () => {
    if (!gonderilebilir || !secim.il || !secim.ilce || !secim.mahalle) return;
    setBekliyor(true);
    setHata('');
    setAlanHatalari({});
    const girdi = {
      baslik: baslik.trim(), il: secim.il.id, ilce: secim.ilce.id, mahalle: secim.mahalle.id,
      acik_adres: acikAdres.trim(), bina_no: binaNo.trim(), kat: kat.trim(), daire: daire.trim(), tarif: tarif.trim(),
    };
    try {
      const cevap = duzenleme ? await api.adresGuncelle(Number(id), girdi) : await api.adresEkle(girdi);
      await kayitMahallesiSil().catch(() => {});
      Alert.alert(duzenleme ? 'Adres güncellendi' : 'Adres kaydedildi', cevap.mesaj.replace(/^Adres kaydedildi\. /, ''),
        [{ text: 'Tamam', onPress: () => router.back() }], { cancelable: false });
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
  const baslikYazi = duzenleme ? 'Adresi düzenle' : 'Yeni adres';

  if (yuklemeHatasi) {
    return (
      <View style={{ flex: 1 }}>
        <UstCubuk baslik={baslikYazi} />
        <HataEkrani mesaj={yuklemeHatasi} tekrar={yukle} />
      </View>
    );
  }

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik={baslikYazi} />
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={{ padding: 16, paddingBottom: 32 + alt }} keyboardShouldPersistTaps="handled">
          {!hazir ? (
            <><IskeletKutu h={52} /><IskeletKutu h={52} /><IskeletKutu h={52} /></>
          ) : (
            <>
              <MahalleSecici secim={secim} degisti={setSecim} />
              {alanHatasi('il')}
              {alanHatasi('ilce')}
              {alanHatasi('mahalle')}
              {secim.ilce && !secim.listeVar ? (
                // Web'deki kuralın aynısı: mahallesi yüklü olmayan ilçede adres açılmaz, talep bırakılır.
                <View style={[st.bilgi, { backgroundColor: renk.sariZemin }]}>
                  <Text style={st.bilgiYazi}>
                    Bu ilçenin mahalle listesi henüz yüklü değil, adres kaydedilemiyor. Mahallenizi bırakın, gönderim
                    açıldığında haber verelim.
                  </Text>
                  <Dugme yazi="Mahallenize gelmemizi isteyin" tur="ikincil" onPress={() => router.push('/mahallem')}
                    style={{ marginTop: 10 }} />
                </View>
              ) : null}
              {hizmet ? (
                <HizmetKutusu bilgi={hizmet} mahalleTalebi={() => router.push('/mahallem')}
                  kargoCumlesi="adresi yine de kaydedebilirsiniz" />
              ) : null}

              <Text style={st.etiket}>Sokak, cadde, apartman</Text>
              <TextInput style={[st.girdi, { minHeight: 72, paddingTop: 12, textAlignVertical: 'top' }]}
                value={acikAdres} onChangeText={setAcikAdres} multiline
                placeholder="Örnek: Atatürk Cd. Gül Apt." placeholderTextColor={renk.acikGri} />
              {alanHatasi('acik_adres')}

              <View style={{ flexDirection: 'row', gap: 10 }}>
                {([['Bina no', binaNo, setBinaNo], ['Kat', kat, setKat], ['Daire', daire, setDaire]] as const).map(
                  ([etiket, deger, degis]) => (
                    <View key={etiket} style={{ flex: 1 }}>
                      <Text style={st.etiket}>{etiket}</Text>
                      <TextInput style={st.girdi} value={deger} onChangeText={(t) => degis(t.slice(0, 10))} />
                    </View>
                  ))}
              </View>
              {alanHatasi('bina_no')}
              {alanHatasi('kat')}
              {alanHatasi('daire')}

              <Text style={st.etiket}>Adres adı</Text>
              <TextInput style={st.girdi} value={baslik} onChangeText={(t) => setBaslik(t.slice(0, 40))}
                placeholder="Ev, İş, Annem" placeholderTextColor={renk.acikGri} />
              {alanHatasi('baslik')}

              <Text style={st.etiket}>Kuryeye not (isteğe bağlı)</Text>
              <TextInput style={st.girdi} value={tarif} onChangeText={(t) => setTarif(t.slice(0, 200))}
                placeholder="Zil çalışmıyor, arayın." placeholderTextColor={renk.acikGri} />
              {alanHatasi('tarif')}

              {hata ? <Text style={st.hata}>{hata}</Text> : null}
              <Dugme yazi="Kaydet" onPress={kaydet} kapali={!gonderilebilir} bekliyor={bekliyor} style={{ marginTop: 18 }} />
            </>
          )}
        </ScrollView>
      </KeyboardAvoidingView>
    </View>
  );
}

const st = StyleSheet.create({
  etiket: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.koyu, marginTop: 12, marginBottom: 6 },
  girdi: {
    minHeight: 52, backgroundColor: renk.beyaz, borderWidth: 1, borderColor: renk.cizgi, borderRadius: kose.kart,
    paddingHorizontal: 14, fontFamily: yazi.govde, fontSize: 16, color: renk.koyu,
  },
  alanHata: { fontFamily: yazi.govdeKalin, fontSize: 13, color: renk.hata, marginTop: 4 },
  hata: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.hata, marginTop: 12, lineHeight: 20 },
  bilgi: { marginTop: 12, padding: 14, borderRadius: kose.kart },
  bilgiYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, lineHeight: 20 },
});
