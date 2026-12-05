// Kurye · Teslim: telefon, adres, yol tarifi, mühür numarası, tutar; altta
// "Kodu okut" (müşterinin QR'ı → teslim o anda kesinleşir), "Teslim ettim" (kodsuz, müşteri onayı
// ya da 24 saat beklenir) ve "Ulaşılamadı" (dört sebepten biri zorunlu: 1. kez rotanın sonuna,
// 2. kez sipariş kapanır). Kurallar sunucuda: lojistik/islemler.py.

import { useCallback, useState } from 'react';
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useFocusEffect, useLocalSearchParams, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../../../api/istemci';
import type { Durak } from '../../../api/turler';
import { ara, DurumRozeti, haritadaAc, hataMetni } from '../../../bilesenler/kurye';
import { Dugme, HataEkrani, IskeletKutu, UstCubuk } from '../../../bilesenler/ortak';
import { kose, renk, yazi } from '../../../tema';
import { paraYaz, telefonYaz } from '../../../yardimci';

// Sunucudaki dört sebep (lojistik/islemler.ULASILAMADI_SEBEPLERI). Liste /kurye/bugun/ ile de geliyor;
// ağ yavaşken ekran boş kalmasın diye burada da yazılı, anahtarlar aynı.
const SEBEPLER = [
  { anahtar: 'kapi', ad: 'Kapı açılmadı' },
  { anahtar: 'adres', ad: 'Adres bulunamadı' },
  { anahtar: 'telefon', ad: 'Telefon cevapsız' },
  { anahtar: 'kabul', ad: 'Müşteri kabul etmedi' },
];

function Blok({ etiket, children }: { etiket: string; children: React.ReactNode }) {
  return (
    <View style={st.blok}>
      <Text style={st.etiket}>{etiket}</Text>
      {children}
    </View>
  );
}

export default function KuryeTeslimEkrani() {
  const router = useRouter();
  const { numara } = useLocalSearchParams<{ numara: string }>();
  const alt = useSafeAreaInsets().bottom;
  const [durak, setDurak] = useState<Durak | null>(null);
  const [hata, setHata] = useState('');
  const [islemHatasi, setIslemHatasi] = useState('');
  const [sebep, setSebep] = useState('');
  const [bekliyor, setBekliyor] = useState(false);
  const [mesaj, setMesaj] = useState('');

  const yukle = useCallback(async () => {
    try {
      setDurak(await api.kuryeDurak(numara));
      setHata('');
    } catch (e) {
      setHata(hataMetni(e));
    }
  }, [numara]);
  useFocusEffect(useCallback(() => { yukle(); }, [yukle]));

  const islem = async (is: () => Promise<Durak>, sonra: (d: Durak) => string) => {
    setBekliyor(true);
    setIslemHatasi('');
    try {
      const d = await is();
      setDurak({ ...d, teslim_edilebilir: d.durum === 'hazirlaniyor' || d.durum === 'yolda' });
      setMesaj(sonra(d));
      setSebep('');
    } catch (e) {
      setIslemHatasi(hataMetni(e));
    } finally {
      setBekliyor(false);
    }
  };

  const kodsuzTeslim = () =>
    Alert.alert('Kod okutmadan teslim edilsin mi?', 'Müşteri onaylayana ya da 24 saat geçene kadar teslim kesinleşmez.', [
      { text: 'Vazgeç', style: 'cancel' },
      { text: 'Teslim ettim', onPress: () => islem(() => api.kuryeTeslim(numara), () => 'Teslim edildi.') },
    ]);

  const ulasilamadi = () => {
    const ikinci = (durak?.ulasilamadi_sayisi ?? 0) > 0;
    const gonder = () => islem(() => api.kuryeUlasilamadi(numara, sebep), (d) =>
      d.durum === 'teslim_edilemedi'
        ? 'İkinci kez ulaşılamadı. Sipariş kapandı; paketi depoya geri getirin.'
        : 'Ulaşılamadı. Sipariş rotanın sonuna alındı; rotayı bitirince bir daha deneyin.');
    if (!ikinci) return gonder();
    Alert.alert('İkinci deneme de olmadı mı?', 'Sipariş kapanır ("Teslim edilemedi"), paket depoya döner.', [
      { text: 'Vazgeç', style: 'cancel' },
      { text: 'Evet, ulaşılamadı', style: 'destructive', onPress: gonder },
    ]);
  };

  const baslik = durak?.ad_soyad ?? 'Teslim';
  if (hata && !durak) {
    return <View style={{ flex: 1 }}><UstCubuk baslik={baslik} /><HataEkrani mesaj={hata} tekrar={yukle} /></View>;
  }
  if (!durak) {
    return (
      <View style={{ flex: 1 }}>
        <UstCubuk baslik={baslik} />
        <View style={{ padding: 14 }}><IskeletKutu h={90} /><IskeletKutu h={140} /><IskeletKutu h={90} /></View>
      </View>
    );
  }

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik={baslik} />
      <ScrollView contentContainerStyle={{ padding: 14, paddingBottom: 24 + alt }}>
        <Text style={st.ust}>{durak.numara}</Text>
        <DurumRozeti durak={durak} />
        {mesaj ? <View style={st.mesaj}><Text style={st.mesajYazi}>{mesaj}</Text></View> : null}

        <Blok etiket="TELEFON">
          <Pressable onPress={() => ara(durak)} accessibilityRole="button">
            <Text style={st.telefon}>📞 {telefonYaz(durak.telefon)}</Text>
          </Pressable>
        </Blok>

        <Blok etiket="ADRES">
          <Text style={st.adres}>{durak.acik_adres}</Text>
          <Text style={st.adres}>{durak.mahalle} Mahallesi, {durak.ilce}</Text>
          {durak.tarif ? <View style={st.tarif}><Text style={st.tarifYazi}>💬 {durak.tarif}</Text></View> : null}
          <Dugme yazi="🗺 Yol tarifi" tur="ikincil" onPress={() => haritadaAc(durak)} style={{ marginTop: 12 }} />
        </Blok>

        {/* Kapıda müşteriyle birlikte bakılır: mühürdeki numara bununla aynı ve sağlam mı. */}
        <Blok etiket="MÜHÜR">
          {durak.paketler.length ? (
            durak.paketler.map((p) => <Text key={p.muhur_no} style={st.muhur}>{p.muhur_no}</Text>)
          ) : (
            <Text style={st.adres}>Paket henüz mühürlenmedi.</Text>
          )}
        </Blok>

        <Blok etiket="TUTAR">
          {/* Kapıda ödeme yok, kart önceden çekiliyor. Tutar yalnızca müşteri sorarsa söylensin. */}
          <Text style={st.adres}>{paraYaz(durak.tutar)} · kartından çekilir</Text>
          <Text style={st.kucuk}>Kapıda ödeme alınmaz.</Text>
          {durak.eksik_kalemler.map((k) => (
            <Text key={k.urun_adi} style={st.uyari}>
              {k.urun_adi}: {k.bulunamadi ? 'bulunamadı' : 'eksik'} — müşteriye söyleyin
            </Text>
          ))}
        </Blok>

        {islemHatasi ? <Text style={st.uyari}>{islemHatasi}</Text> : null}

        {durak.teslim_edilebilir ? (
          <>
            <Dugme yazi="Kodu okut ve teslim et" bekliyor={bekliyor}
              onPress={() => router.push({ pathname: '/kurye/okut/[numara]', params: { numara } })}
              style={{ marginTop: 6 }} />
            <Dugme yazi="✓ Teslim ettim (kodsuz)" tur="ikincil" onPress={kodsuzTeslim} kapali={bekliyor}
              style={{ marginTop: 10 }} />

            <View style={[st.blok, { marginTop: 16 }]}>
              <Text style={st.etiket}>
                {durak.ulasilamadi_sayisi > 0 ? 'İKİNCİ DENEME DE OLMADIYSA — NEDEN?' : 'ULAŞILAMADIYSA — NEDEN?'}
              </Text>
              {SEBEPLER.map((s) => (
                <Pressable key={s.anahtar} style={st.sebep} onPress={() => setSebep(s.anahtar)}
                  accessibilityRole="radio" accessibilityState={{ selected: sebep === s.anahtar }}>
                  <View style={[st.daire, sebep === s.anahtar && st.daireSecili]} />
                  <Text style={st.sebepYazi}>{s.ad}</Text>
                </Pressable>
              ))}
              <Dugme yazi="Ulaşılamadı" tur="tehlike" onPress={ulasilamadi} kapali={!sebep || bekliyor}
                style={{ marginTop: 8 }} />
              {durak.ulasilamadi_sayisi > 0 ? (
                <Text style={st.uyari}>Bu ikinci deneme: sipariş kapanır, paket depoya döner.</Text>
              ) : null}
            </View>
          </>
        ) : durak.durum === 'teslim_edildi' ? (
          <View style={st.mesaj}><Text style={st.mesajYazi}>Teslim edildi{durak.kodla_onaylandi ? ' · kod okutuldu' : ''}.</Text></View>
        ) : durak.durum === 'teslim_edilemedi' ? (
          <View style={[st.mesaj, { backgroundColor: renk.sariZemin }]}>
            <Text style={[st.mesajYazi, { color: '#8A5A12' }]}>Teslim edilemedi · paket depoya döner.</Text>
          </View>
        ) : null}
      </ScrollView>
    </View>
  );
}

const st = StyleSheet.create({
  ust: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri },
  blok: { backgroundColor: renk.beyaz, borderWidth: 1, borderColor: renk.cizgi, borderRadius: 16, padding: 16, marginTop: 12 },
  etiket: { fontFamily: yazi.govdeKalin, fontSize: 12, letterSpacing: 1.2, color: renk.acikGri, marginBottom: 6 },
  telefon: { fontFamily: yazi.govdeKalin, fontSize: 26, color: renk.bostan, minHeight: 44 },
  adres: { fontFamily: yazi.govde, fontSize: 19, color: renk.koyu, lineHeight: 26 },
  kucuk: { fontFamily: yazi.govde, fontSize: 14, color: renk.gri, marginTop: 4 },
  tarif: { marginTop: 10, backgroundColor: '#FFFBF4', borderWidth: 1, borderColor: '#F0D9B6', borderRadius: 12, padding: 10 },
  tarifYazi: { fontFamily: yazi.govde, fontSize: 17, color: renk.koyu },
  muhur: { fontFamily: yazi.govdeKalin, fontSize: 24, color: renk.koyu, letterSpacing: 1 },
  uyari: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.hata, marginTop: 8 },
  mesaj: { backgroundColor: renk.yesilZemin, borderRadius: kose.kart, padding: 14, marginTop: 12 },
  mesajYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.bostan, lineHeight: 22 },
  sebep: { flexDirection: 'row', alignItems: 'center', minHeight: 48, gap: 12 },
  sebepYazi: { fontFamily: yazi.govde, fontSize: 17, color: renk.koyu },
  daire: { width: 24, height: 24, borderRadius: 12, borderWidth: 2, borderColor: renk.acikGri },
  daireSecili: { borderColor: renk.hata, borderWidth: 7 },
});
