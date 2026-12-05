// Ürün: görsel yerine ikon, ad ve fiyat, tazelik kutusu, miktar seçici, "sepete ekle".
// Miktar satış adımıyla artar; alt sınırı ve stok kuralını sunucu denetler (Sepet.ekle),
// hata cümlesi olduğu gibi gösterilir.

import { useCallback, useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiHatasi } from '../../api/istemci';
import type { UrunDetay } from '../../api/turler';
import { Arti, Eksi } from '../../bilesenler/ikonlar';
import { Dugme, HataEkrani, IskeletKutu, KategoriIkonu, Rozet, UstCubuk } from '../../bilesenler/ortak';
import { DOKUNMA, kose, renk, yazi } from '../../tema';
import { miktarGonder, miktarYaz, paraYaz, sayi } from '../../yardimci';

export default function UrunEkrani() {
  const { slug } = useLocalSearchParams<{ slug: string }>();
  const router = useRouter();
  const alt = useSafeAreaInsets().bottom;
  const [urun, setUrun] = useState<UrunDetay | null>(null);
  const [hata, setHata] = useState('');
  const [miktar, setMiktar] = useState(0);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [sonuc, setSonuc] = useState<{ tamam: boolean; mesaj: string } | null>(null);

  const yukle = useCallback(async () => {
    try {
      const u = await api.urun(slug);
      setUrun(u);
      setMiktar(sayi(u.baslangic_miktari) || sayi(u.satis_adimi) || 1);
      setHata('');
    } catch (e) {
      setHata(e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.');
    }
  }, [slug]);

  useEffect(() => { yukle(); }, [yukle]);

  if (!urun) {
    return (
      <View style={{ flex: 1 }}>
        <UstCubuk baslik="Ürün" />
        {hata ? <HataEkrani mesaj={hata} tekrar={yukle} /> : (
          <View style={{ padding: 16 }}>
            <IskeletKutu h={180} />
            <IskeletKutu h={28} w="70%" />
            <IskeletKutu h={20} w="40%" />
            <IskeletKutu h={90} />
            <IskeletKutu h={56} />
          </View>
        )}
      </View>
    );
  }

  const adim = sayi(urun.satis_adimi) || 1;
  const birim = urun.birim_kisa || urun.birim;
  const degistir = (yon: 1 | -1) => {
    setSonuc(null);
    // Kayan nokta artığı birikmesin diye adım sayısı üzerinden hesaplanır.
    const adet = Math.round(miktar / adim) + yon;
    setMiktar(Math.max(adim, adet * adim));
  };
  const tutar = miktar * sayi(urun.fiyat);

  const ekle = async () => {
    setGonderiliyor(true);
    setSonuc(null);
    try {
      await api.sepeteEkle(urun.slug, miktarGonder(miktar));
      setSonuc({ tamam: true, mesaj: `${miktarYaz(miktar, birim, urun.tartili_mi)} ${urun.ad} sepete eklendi.` });
    } catch (e) {
      setSonuc({ tamam: false, mesaj: e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.' });
    } finally {
      setGonderiliyor(false);
    }
  };

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik={urun.kategori.ad} />
      <ScrollView contentContainerStyle={{ padding: 16, paddingBottom: 24 + alt }}>
        <View style={st.gorsel}>
          <KategoriIkonu slug={urun.kategori.slug} boyut={72} />
        </View>

        <View style={st.rozetler}>
          {urun.taze_mi && urun.tazelik_metni ? <Rozet tur="taze" yazi={urun.tazelik_metni} /> : null}
          {urun.kargoya_uygun ? <Rozet tur="kargo" yazi="KARGOYA UYGUN" /> : null}
        </View>

        <Text style={st.ad}>{urun.ad}</Text>
        <Text style={st.fiyat}>
          {paraYaz(urun.fiyat)}
          <Text style={st.birim}> / {birim}</Text>
        </Text>
        <Text style={st.adimBilgi}>
          {urun.birim.toLocaleLowerCase('tr-TR')} · en az {miktarYaz(adim, birim, urun.tartili_mi)}
          {urun.ambalaj_bilgisi ? ` · ${urun.ambalaj_bilgisi}` : ''}
        </Text>

        {urun.taze_mi ? (
          <View style={[st.kutu, { backgroundColor: renk.yesilZemin, borderColor: renk.yesilZemin }]}>
            <Text style={[st.kutuBaslik, { color: renk.bostan }]}>{urun.tazelik_metni || 'Taze ürün'}</Text>
            <Text style={st.kutuYazi}>
              Bu ürün teslim sabahı hazırlanır, depoda beklemez. Kesim saatine kadar verilen siparişler kadar hazırlanır.
            </Text>
          </View>
        ) : null}

        {urun.tartili_mi ? (
          <View style={st.kutu}>
            <Text style={st.kutuBaslik}>Tartılı ürün</Text>
            <Text style={st.kutuYazi}>
              Teslim sabahı tartılır; tutar birkaç gram oynayabilir. Kartınızdan yalnızca gerçek tutar çekilir.
            </Text>
          </View>
        ) : null}

        {urun.aciklama ? <Text style={st.aciklama}>{urun.aciklama}</Text> : null}
        {urun.uyari_metni ? <Text style={[st.aciklama, { color: renk.harman }]}>{urun.uyari_metni}</Text> : null}

        {!urun.stokta ? (
          <View style={[st.kutu, { backgroundColor: renk.sariZemin, borderColor: renk.sariZemin }]}>
            <Text style={[st.kutuBaslik, { color: renk.harman }]}>{urun.etiket || 'Şu an satışta değil'}</Text>
            {urun.durum_notu ? <Text style={st.kutuYazi}>{urun.durum_notu}</Text> : null}
          </View>
        ) : (
          <>
            <Text style={st.bolum}>MİKTAR</Text>
            <View style={st.secici}>
              <Pressable style={st.seciciDugme} onPress={() => degistir(-1)} accessibilityLabel="Azalt"
                disabled={miktar <= adim}>
                <Eksi renk={miktar <= adim ? renk.acikGri : renk.bostan} />
              </Pressable>
              <View style={{ flex: 1, alignItems: 'center' }}>
                <Text style={st.miktar}>{miktarYaz(miktar, birim, urun.tartili_mi)}</Text>
                <Text style={st.tutar}>{urun.tartili_mi ? 'yaklaşık ' : ''}{paraYaz(tutar)}</Text>
              </View>
              <Pressable style={st.seciciDugme} onPress={() => degistir(1)} accessibilityLabel="Artır">
                <Arti renk={renk.bostan} />
              </Pressable>
            </View>

            <Dugme yazi="Sepete ekle" onPress={ekle} bekliyor={gonderiliyor} style={{ marginTop: 16 }} />
          </>
        )}

        {sonuc ? (
          <View style={[st.sonuc, { backgroundColor: sonuc.tamam ? renk.yesilZemin : renk.sariZemin }]}>
            <Text style={[st.kutuYazi, { color: sonuc.tamam ? renk.bostan : renk.hata }]}>{sonuc.mesaj}</Text>
            {sonuc.tamam ? (
              <View style={{ flexDirection: 'row', gap: 10, marginTop: 10 }}>
                <Dugme yazi="Sepete git" onPress={() => router.navigate('/sepet')} style={{ flex: 1 }} />
                <Dugme yazi="Alışverişe dön" tur="ikincil" onPress={() => router.back()} style={{ flex: 1 }} />
              </View>
            ) : null}
          </View>
        ) : null}
      </ScrollView>
    </View>
  );
}

const st = StyleSheet.create({
  gorsel: {
    height: 180, borderRadius: kose.kart, backgroundColor: renk.yesilZemin,
    alignItems: 'center', justifyContent: 'center',
  },
  rozetler: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 14 },
  ad: { fontFamily: yazi.baslik, fontSize: 26, color: renk.koyu, marginTop: 8 },
  fiyat: { fontFamily: yazi.baslik, fontSize: 22, color: renk.bostan, marginTop: 6 },
  birim: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri },
  adimBilgi: { fontFamily: yazi.govde, fontSize: 14, color: renk.gri, marginTop: 4 },
  kutu: {
    marginTop: 14, padding: 14, borderRadius: kose.kart, backgroundColor: renk.beyaz,
    borderWidth: 1, borderColor: renk.cizgi,
  },
  kutuBaslik: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.koyu },
  kutuYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, marginTop: 4, lineHeight: 20 },
  aciklama: { fontFamily: yazi.govde, fontSize: 15, color: renk.koyu, marginTop: 14, lineHeight: 22 },
  bolum: { fontFamily: yazi.govdeKalin, fontSize: 12, letterSpacing: 1.2, color: renk.gri, marginTop: 22, marginBottom: 8 },
  secici: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: renk.beyaz, borderRadius: kose.kart,
    borderWidth: 1, borderColor: renk.cizgi, padding: 8,
  },
  seciciDugme: {
    width: 52, height: 52, borderRadius: kose.hap, backgroundColor: renk.yesilZemin,
    alignItems: 'center', justifyContent: 'center', minWidth: DOKUNMA,
  },
  miktar: { fontFamily: yazi.baslik, fontSize: 22, color: renk.koyu },
  tutar: { fontFamily: yazi.govde, fontSize: 14, color: renk.gri, marginTop: 2 },
  sonuc: { marginTop: 14, padding: 14, borderRadius: kose.kart },
});
