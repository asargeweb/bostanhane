// Sipariş detayı: teslim kodu (QR) → mühür numarası → durum çizgisi → ürünler (bulunamayanlar ayrı)
// → teslimat → ödeme → iptal / "eksiksiz teslim aldım".

import { useCallback, useState } from 'react';
import { RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useFocusEffect, useLocalSearchParams } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiHatasi } from '../../api/istemci';
import type { Siparis, SiparisKalemi } from '../../api/turler';
import { Dugme, HataEkrani, IskeletKutu, UstCubuk } from '../../bilesenler/ortak';
import QrKod from '../../bilesenler/QrKod';
import { kose, renk, yazi } from '../../tema';
import { miktarYaz, paraYaz, sayi, tarihYaz } from '../../yardimci';

const hataMetni = (e: unknown) => (e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.');

function zamanYaz(iso: string | null) {
  if (!iso) return '';
  const m = /^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})/.exec(iso);
  return m ? `${tarihYaz(m[1])} ${m[2]}.${m[3]}` : '';
}

function DurumCizgisi({ adimlar }: { adimlar: Siparis['adimlar'] }) {
  return (
    <View>
      {adimlar.map((a, i) => {
        const son = i === adimlar.length - 1;
        const iptal = a.ad === 'iptal';
        const nokta = a.tamam ? (iptal ? renk.hata : renk.bostan) : renk.cizgi;
        return (
          <View key={a.ad} style={{ flexDirection: 'row' }}>
            <View style={{ alignItems: 'center', width: 22 }}>
              <View style={[st.nokta, { backgroundColor: nokta }]} />
              {!son ? <View style={[st.cizgi, { backgroundColor: adimlar[i + 1].tamam ? renk.bostan : renk.cizgi }]} /> : null}
            </View>
            <View style={{ flex: 1, paddingLeft: 10, paddingBottom: son ? 0 : 16 }}>
              <Text style={[st.adimBaslik, !a.tamam && { color: renk.acikGri }]}>{a.baslik}</Text>
              {a.zaman ? <Text style={st.adimZaman}>{zamanYaz(a.zaman)}</Text> : null}
            </View>
          </View>
        );
      })}
    </View>
  );
}

function KalemSatiri({ k }: { k: SiparisKalemi }) {
  const birim = k.birim;
  const istenen = miktarYaz(sayi(k.siparis_miktari), birim, k.tartili_mi);
  const gelen = k.teslim_miktari !== null ? miktarYaz(sayi(k.teslim_miktari), birim, k.tartili_mi) : null;
  return (
    <View style={st.kalem}>
      <View style={{ flex: 1 }}>
        <Text style={[st.kalemAd, k.bulunamadi && st.ustuCizili]}>{k.urun_adi}</Text>
        <Text style={st.kalemAlt}>
          {istenen}{gelen && gelen !== istenen && !k.bulunamadi ? ` istendi · ${gelen} tartıldı` : ''}
        </Text>
        {k.bulunamadi ? (
          <Text style={st.dusulen}>Bulunamadı · {paraYaz(k.dusulen_tutar)} düşüldü</Text>
        ) : k.eksik && k.dusulen_tutar ? (
          <Text style={st.dusulen}>Eksik geldi · {paraYaz(k.dusulen_tutar)} düşüldü</Text>
        ) : null}
      </View>
      <Text style={[st.kalemTutar, k.bulunamadi && st.ustuCizili]}>{paraYaz(k.tutar)}</Text>
    </View>
  );
}

// ==========================================================================
export default function SiparisDetayEkrani() {
  const { numara, yeni } = useLocalSearchParams<{ numara: string; yeni?: string }>();
  const alt = useSafeAreaInsets().bottom;
  const [sp, setSp] = useState<Siparis | null>(null);
  const [hata, setHata] = useState('');
  const [islemHatasi, setIslemHatasi] = useState('');
  const [bekliyor, setBekliyor] = useState(false);
  const [iptalSor, setIptalSor] = useState(false);
  const [uyari, setUyari] = useState('');
  const [yenileniyor, setYenileniyor] = useState(false);

  const yukle = useCallback(async () => {
    try {
      setSp(await api.siparis(numara));
      setHata('');
    } catch (e) {
      setHata(hataMetni(e));
    }
  }, [numara]);

  useFocusEffect(useCallback(() => { yukle(); }, [yukle]));

  const islem = async (is: () => Promise<Siparis>) => {
    setBekliyor(true);
    setIslemHatasi('');
    try {
      const yeniSp = await is();
      setSp(yeniSp);
      if (yeniSp.uyari) setUyari(yeniSp.uyari);
    } catch (e) {
      setIslemHatasi(hataMetni(e));
    } finally {
      setBekliyor(false);
      setIptalSor(false);
    }
  };

  if (!sp) {
    return (
      <View style={{ flex: 1 }}>
        <UstCubuk baslik="Sipariş" />
        {hata ? <HataEkrani mesaj={hata} tekrar={yukle} /> : (
          <View style={{ padding: 16 }}>
            <IskeletKutu h={60} />
            <IskeletKutu h={220} />
            <IskeletKutu h={160} />
            <IskeletKutu h={120} />
          </View>
        )}
      </View>
    );
  }

  const bulunan = sp.kalemler.filter((k) => !k.bulunamadi);
  const bulunamayan = sp.kalemler.filter((k) => k.bulunamadi);
  const takvim = sp.teslimat.takvim;

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik={sp.numara} />
      <ScrollView
        contentContainerStyle={{ padding: 16, paddingBottom: 32 + alt }}
        refreshControl={<RefreshControl refreshing={yenileniyor} tintColor={renk.bostan}
          onRefresh={async () => { setYenileniyor(true); await yukle(); setYenileniyor(false); }} />}
      >
        {yeni === '1' ? (
          <View style={[st.kutu, { backgroundColor: renk.yesilZemin, borderColor: renk.yesilZemin }]}>
            <Text style={[st.kutuBaslik, { color: renk.bostan }]}>Siparişiniz alındı.</Text>
            <Text style={st.kutuYazi}>Kesim saatine kadar iptal edebilirsiniz.</Text>
          </View>
        ) : null}
        {sp.deneme ? (
          <Text style={st.deneme}>Deneme siparişi: gerçek değildir, karttan para çekilmez.</Text>
        ) : null}

        <Text style={st.durum}>{sp.durum_metni}</Text>
        {takvim ? (
          <Text style={st.altYazi}>{takvim.mahalle} · {tarihYaz(takvim.tarih, takvim.gun_adi)} teslimatı</Text>
        ) : null}

        {sp.teslim_kodu ? (
          <View style={[st.kutu, { alignItems: 'center' }]}>
            <Text style={st.kutuBaslik}>Teslim kodunuz</Text>
            <Text style={[st.kutuYazi, { textAlign: 'center' }]}>Kurye kapıda bu kodu okutur; paketi siz almış olursunuz.</Text>
            <View style={{ marginTop: 12 }}>
              <QrKod deger={sp.teslim_kodu} boyut={200} renk={renk.koyu} />
            </View>
            <Text style={st.kod} selectable>{sp.teslim_kodu}</Text>
          </View>
        ) : null}

        {sp.paketler.length > 0 ? (
          <View style={st.kutu}>
            <Text style={st.kutuBaslik}>Mühür numarası</Text>
            <Text style={st.kutuYazi}>Paketi alırken mühürdeki numaranın bununla aynı ve sağlam olduğuna bakın.</Text>
            {sp.paketler.map((p) => <Text key={p.muhur_no} style={st.muhur}>{p.muhur_no}</Text>)}
          </View>
        ) : null}

        <Text style={st.bolum}>DURUM</Text>
        <View style={st.blok}><DurumCizgisi adimlar={sp.adimlar} /></View>

        <Text style={st.bolum}>ÜRÜNLER</Text>
        <View style={st.blok}>
          {bulunan.map((k) => <KalemSatiri key={k.id} k={k} />)}
          {bulunamayan.length > 0 ? (
            <>
              <Text style={st.altBolum}>Bulunamayanlar</Text>
              {bulunamayan.map((k) => <KalemSatiri key={k.id} k={k} />)}
            </>
          ) : null}
        </View>

        <Text style={st.bolum}>TESLİMAT</Text>
        <View style={st.blok}>
          <Text style={st.kalemAd}>{sp.teslimat.ad_soyad}</Text>
          <Text style={st.kutuYazi}>{sp.teslimat.acik_adres}</Text>
          <Text style={st.kutuYazi}>{sp.teslimat.mahalle} · {sp.teslimat.ilce} / {sp.teslimat.il}</Text>
          {sp.teslimat.tarif ? <Text style={[st.kutuYazi, { color: renk.gri }]}>{sp.teslimat.tarif}</Text> : null}
        </View>

        <Text style={st.bolum}>ÖDEME</Text>
        <View style={st.blok}>
          <View style={st.satir}><Text style={st.satirSol}>Ürünler</Text><Text style={st.satirSag}>{paraYaz(sp.ara_toplam)}</Text></View>
          <View style={st.satir}>
            <Text style={st.satirSol}>Teslimat</Text>
            <Text style={st.satirSag}>{sayi(sp.teslimat_ucreti) ? paraYaz(sp.teslimat_ucreti) : 'Ücretsiz'}</Text>
          </View>
          <View style={[st.satir, st.toplamSatir]}>
            <Text style={st.toplam}>Toplam</Text><Text style={st.toplam}>{paraYaz(sp.toplam)}</Text>
          </View>
          {sayi(sp.odeme.bloke) > 0 ? (
            <View style={st.satir}><Text style={st.satirSol}>Kartta bloke</Text><Text style={st.satirSag}>{paraYaz(sp.odeme.bloke)}</Text></View>
          ) : null}
          {sayi(sp.odeme.cekilen) > 0 ? (
            <View style={st.satir}><Text style={st.satirSol}>Çekilen</Text><Text style={st.satirSag}>{paraYaz(sp.odeme.cekilen)}</Text></View>
          ) : null}
          {sayi(sp.odeme.iade) > 0 ? (
            <View style={st.satir}><Text style={st.satirSol}>İade</Text><Text style={st.satirSag}>{paraYaz(sp.odeme.iade)}</Text></View>
          ) : null}
          <Text style={[st.altYazi, { marginTop: 6 }]}>{sp.odeme_durumu_metni}</Text>
        </View>

        {uyari ? <Text style={[st.hata, { color: renk.harman }]}>{uyari}</Text> : null}
        {islemHatasi ? <Text style={st.hata}>{islemHatasi}</Text> : null}

        {sp.onay_bekliyor ? (
          <Dugme yazi="Eksiksiz teslim aldım" bekliyor={bekliyor} style={{ marginTop: 16 }}
            onPress={() => islem(() => api.teslimOnayi(sp.numara))} />
        ) : null}

        {sp.iptal_edilebilir ? (
          iptalSor ? (
            <View style={[st.kutu, { backgroundColor: renk.sariZemin, borderColor: renk.sariZemin }]}>
              <Text style={st.kutuBaslik}>Sipariş iptal edilsin mi?</Text>
              <View style={{ flexDirection: 'row', gap: 10, marginTop: 12 }}>
                <Dugme yazi="Vazgeç" tur="ikincil" onPress={() => setIptalSor(false)} style={{ flex: 1 }} />
                <Dugme yazi="İptal et" tur="tehlike" bekliyor={bekliyor} style={{ flex: 1 }}
                  onPress={() => islem(() => api.siparisIptal(sp.numara))} />
              </View>
            </View>
          ) : (
            <Dugme yazi="Siparişi iptal et" tur="tehlike" onPress={() => setIptalSor(true)} style={{ marginTop: 16 }} />
          )
        ) : null}
      </ScrollView>
    </View>
  );
}

const st = StyleSheet.create({
  deneme: {
    fontFamily: yazi.govde, fontSize: 13, color: renk.harman, backgroundColor: renk.sariZemin,
    borderRadius: kose.kart, padding: 10, marginBottom: 10,
  },
  durum: { fontFamily: yazi.baslik, fontSize: 26, color: renk.koyu },
  altYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.gri, marginTop: 2 },
  kutu: {
    marginTop: 14, padding: 14, borderRadius: kose.kart, backgroundColor: renk.beyaz,
    borderWidth: 1, borderColor: renk.cizgi,
  },
  kutuBaslik: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.koyu },
  kutuYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, marginTop: 4, lineHeight: 20 },
  kod: { fontFamily: yazi.govdeKalin, fontSize: 13, color: renk.gri, marginTop: 8, letterSpacing: 0.5 },
  muhur: { fontFamily: yazi.baslik, fontSize: 24, color: renk.bostan, marginTop: 8, letterSpacing: 1 },
  bolum: { fontFamily: yazi.govdeKalin, fontSize: 12, letterSpacing: 1.2, color: renk.gri, marginTop: 22, marginBottom: 8 },
  altBolum: { fontFamily: yazi.govdeKalin, fontSize: 13, color: renk.hata, marginTop: 12, marginBottom: 2 },
  blok: { backgroundColor: renk.beyaz, borderRadius: kose.kart, borderWidth: 1, borderColor: renk.cizgi, padding: 14 },

  nokta: { width: 14, height: 14, borderRadius: 7, marginTop: 3 },
  cizgi: { width: 2, flex: 1, marginVertical: 2 },
  adimBaslik: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.koyu },
  adimZaman: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri, marginTop: 1 },

  kalem: { flexDirection: 'row', alignItems: 'flex-start', paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: renk.krem },
  kalemAd: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.koyu },
  kalemAlt: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri, marginTop: 2 },
  kalemTutar: { fontFamily: yazi.govde, fontSize: 15, color: renk.koyu, marginLeft: 8 },
  ustuCizili: { textDecorationLine: 'line-through', color: renk.acikGri },
  dusulen: { fontFamily: yazi.govdeKalin, fontSize: 13, color: renk.hata, marginTop: 2 },

  satir: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 4 },
  satirSol: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri },
  satirSag: { fontFamily: yazi.govde, fontSize: 15, color: renk.koyu },
  toplamSatir: { borderTopWidth: 1, borderTopColor: renk.cizgi, marginTop: 6, paddingTop: 10 },
  toplam: { fontFamily: yazi.baslik, fontSize: 19, color: renk.koyu },
  hata: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.hata, marginTop: 12 },
});
