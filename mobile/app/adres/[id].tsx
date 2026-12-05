// Adres ekle (id=yeni) / düzenle (id=<numara>). Kayıt adım 2 + adım 3'ün aynısı: il · ilçe · mahalle
// (kurye kutusuyla), sonra sokak · bina · kat · daire · adres adı · not.
// Sepetten açıldıysa (?sepet=1) kayıttan sonra o adres sepette seçilir ve sepete dönülür.
// Kural sunucuda: hesaplar/islemler.adres_kaydet (web Adreslerim de aynısını çağırıyor).

import { useEffect, useState } from 'react';
import { Alert, Text, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { api, ApiHatasi, kayitMahallesiOku, kayitMahallesiSil } from '../../api/istemci';
import type { HizmetAlani } from '../../api/turler';
import AdresAlanlari, { adresTamam, BOS_ADRES } from '../../bilesenler/AdresAlanlari';
import type { AdresBilgisi } from '../../bilesenler/AdresAlanlari';
import { FormKaydirma, st } from '../../bilesenler/form';
import HizmetKutusu from '../../bilesenler/HizmetKutusu';
import MahalleSecici, { BOS_SECIM } from '../../bilesenler/MahalleSecici';
import type { MahalleSecimi } from '../../bilesenler/MahalleSecici';
import { Dugme, HataEkrani, IskeletKutu, UstCubuk } from '../../bilesenler/ortak';
import { kose, renk, yazi } from '../../tema';

export default function AdresEkrani() {
  const router = useRouter();
  const { id, sepet } = useLocalSearchParams<{ id: string; sepet?: string }>();
  const duzenleme = !!id && id !== 'yeni';

  // Seçici ilk açılışta seçimi okur; o yüzden başlangıç seçimi belli olmadan çizilmez.
  const [hazir, setHazir] = useState(false);
  const [yuklemeHatasi, setYuklemeHatasi] = useState('');
  const [secim, setSecim] = useState<MahalleSecimi>(BOS_SECIM);
  const [hizmet, setHizmet] = useState<HizmetAlani | null>(null);
  const [adres, setAdres] = useState<AdresBilgisi>(BOS_ADRES);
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
        setAdres({ acik_adres: a.acik_adres, bina_no: a.bina_no, kat: a.kat, daire: a.daire, baslik: a.baslik, tarif: a.tarif });
      } else {
        // İlk adres "Ev"; sonrakilerde ad boş gelir (aynı ad iki kez olmaz).
        setAdres({ ...BOS_ADRES, baslik: adresler.length === 0 ? 'Ev' : '' });
        // Kayıtta adres açılamadıysa seçilen mahalle telefonda kaldı: form onunla açılır.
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

  const gonderilebilir = !!(secim.il && secim.ilce && secim.mahalle && secim.listeVar) && adresTamam(adres) && !bekliyor;

  const kaydet = async () => {
    if (!gonderilebilir || !secim.il || !secim.ilce || !secim.mahalle) return;
    setBekliyor(true);
    setHata('');
    setAlanHatalari({});
    const girdi = {
      il: secim.il.id, ilce: secim.ilce.id, mahalle: secim.mahalle.id,
      acik_adres: adres.acik_adres.trim(), bina_no: adres.bina_no.trim(), kat: adres.kat.trim(),
      daire: adres.daire.trim(), baslik: adres.baslik.trim(), tarif: adres.tarif.trim(),
    };
    try {
      const cevap = duzenleme ? await api.adresGuncelle(Number(id), girdi) : await api.adresEkle(girdi);
      await kayitMahallesiSil().catch(() => {});
      if (sepet) {
        // Sepetten gelindi: adres sepette seçili olsun, müşteri kaldığı yerden devam etsin.
        await api.teslimatSec({ adres_id: cevap.adres.id }).catch(() => {});
        router.back();
        return;
      }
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
      <FormKaydirma>
        {!hazir ? (
          <><IskeletKutu h={52} /><IskeletKutu h={52} /><IskeletKutu h={52} /></>
        ) : (
          <>
            <MahalleSecici secim={secim} degisti={setSecim} />
            {[...(alanHatalari.il ?? []), ...(alanHatalari.ilce ?? []), ...(alanHatalari.mahalle ?? [])].map((h) => (
              <Text key={h} style={st.alanHata}>{h}</Text>
            ))}
            {secim.ilce && !secim.listeVar ? (
              // Web'deki kuralın aynısı: mahallesi yüklü olmayan ilçede adres açılmaz, talep bırakılır.
              <View style={yerel.bilgi}>
                <Text style={yerel.bilgiYazi}>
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

            <AdresAlanlari adres={adres} degisti={setAdres} hatalar={alanHatalari} />

            {hata ? <Text style={st.hata}>{hata}</Text> : null}
            <Dugme yazi={sepet ? 'Kaydet ve sepete dön' : 'Kaydet'} onPress={kaydet} kapali={!gonderilebilir}
              bekliyor={bekliyor} style={{ marginTop: 18 }} />
          </>
        )}
      </FormKaydirma>
    </View>
  );
}

const yerel = {
  bilgi: { marginTop: 12, padding: 14, borderRadius: kose.kart, backgroundColor: renk.sariZemin },
  bilgiYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, lineHeight: 20 },
} as const;
