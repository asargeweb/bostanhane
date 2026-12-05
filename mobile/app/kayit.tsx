// Üye ol — üç adım (talimat 05.12-3 §1):
//   1. Kim: ad soyad · telefon · şifre (e-posta isteğe bağlı)
//   2. Nerede: il · ilçe · mahalle; altında kurye kutusu (yeşil: teslim günleri, turuncu: kargo notu)
//   3. Adres: sokak · bina · kat · daire · adres adı · not; onaylar; "Üye ol"
// POST /kayit/ token döndürür; hemen ardından POST /adresler/ ile ilk (ve varsayılan) adres açılır.
// Adres açılamazsa üyelik yine açılır ve müşteriye "adresinizi Hesabım'dan ekleyin" denir — sessiz geçilmez.
// Hizmet alanı dışındaki müşteriden de adres alınır: kargo adresi o.

import { useEffect, useState } from 'react';
import { Alert, Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { api, ApiHatasi, kayitMahallesiYaz } from '../api/istemci';
import type { HizmetAlani } from '../api/turler';
import AdresAlanlari, { adresTamam, BOS_ADRES } from '../bilesenler/AdresAlanlari';
import type { AdresBilgisi } from '../bilesenler/AdresAlanlari';
import { FormKaydirma, Girdi, st as fst, useSiradakiler } from '../bilesenler/form';
import HizmetKutusu from '../bilesenler/HizmetKutusu';
import MahalleSecici, { BOS_SECIM, secimTamam } from '../bilesenler/MahalleSecici';
import type { MahalleSecimi } from '../bilesenler/MahalleSecici';
import { Dugme, OnayKutusu, UstCubuk } from '../bilesenler/ortak';
import { useOturum } from '../bilesenler/oturum';
import { yasalAc } from '../bilesenler/yasal';
import { kose, renk, yazi } from '../tema';

const ADIMLAR = ['Kim', 'Nerede', 'Adres'];
// Sunucu bir alanda hata verirse müşteri o alanın olduğu adıma döner.
const ALAN_ADIMI: Record<string, number> = {
  ad_soyad: 0, telefon: 0, sifre: 0, eposta: 0,
  il: 1, ilce: 1, mahalle: 1,
};

function AdimCizgisi({ adim }: { adim: number }) {
  return (
    <View style={st.cizgi}>
      {ADIMLAR.map((ad, i) => (
        <View key={ad} style={{ flex: 1 }}>
          <View style={[st.cubuk, { backgroundColor: i <= adim ? renk.bostan : renk.cizgi }]} />
          <Text style={[st.adimAd, i === adim && { color: renk.bostan }]}>{i + 1}. {ad}</Text>
        </View>
      ))}
    </View>
  );
}

export default function KayitEkrani() {
  const router = useRouter();
  const { kayitOl } = useOturum();
  const [adim, setAdim] = useState(0);
  // 1. adım
  const [adSoyad, setAdSoyad] = useState('');
  const [telefon, setTelefon] = useState('');
  const [sifre, setSifre] = useState('');
  const [sifre2, setSifre2] = useState('');
  const [eposta, setEposta] = useState('');
  // 2. adım
  const [secim, setSecim] = useState<MahalleSecimi>(BOS_SECIM);
  const [hizmet, setHizmet] = useState<HizmetAlani | null>(null);
  // 3. adım
  const [adres, setAdres] = useState<AdresBilgisi>(BOS_ADRES);
  const [kvkk, setKvkk] = useState(false);
  const [kosullar, setKosullar] = useState(false);
  const [duyuru, setDuyuru] = useState(false);

  const [hata, setHata] = useState('');
  const [alanHatalari, setAlanHatalari] = useState<Record<string, string[]>>({});
  const [bekliyor, setBekliyor] = useState(false);
  const s = useSiradakiler(5);

  useEffect(() => {
    setHizmet(null);
    if (!secim.mahalle) return;
    let iptal = false;
    api.hizmetAlani(secim.mahalle.id).then((b) => { if (!iptal) setHizmet(b); }).catch(() => {});
    return () => { iptal = true; };
  }, [secim.mahalle]);

  // Mahalle listesi olmayan ilçede adres açılamaz (mahalle şart); o zaman 3. adımda yalnız onaylar kalır.
  const adresAlinir = secim.listeVar;
  const sifreUyusmuyor = sifre2.length > 0 && sifre !== sifre2;
  const adim1Tamam = adSoyad.trim().length > 0 && telefon.length === 10 && sifre.length > 0 && sifre === sifre2;
  const adim2Tamam = secimTamam(secim);
  const adim3Tamam = (!adresAlinir || adresTamam(adres)) && kvkk && kosullar;

  const gonder = async () => {
    if (!adim1Tamam || !adim2Tamam || !adim3Tamam || bekliyor) return;
    setBekliyor(true);
    setHata('');
    setAlanHatalari({});
    try {
      await kayitOl({
        telefon, ad_soyad: adSoyad.trim(), sifre, eposta: eposta.trim(),
        kvkk_onayi: kvkk, kosullar_onayi: kosullar, duyuru_izni: duyuru,
      }, async () => {
        if (!adresAlinir || !secim.il || !secim.ilce || !secim.mahalle) {
          Alert.alert('Üyeliğiniz açıldı',
            'İlçenizin mahalle listesi henüz yüklü olmadığı için adres kaydedilemedi. Gönderim açıldığında haber vereceğiz.');
          return;
        }
        try {
          await api.adresEkle({
            il: secim.il.id, ilce: secim.ilce.id, mahalle: secim.mahalle.id,
            acik_adres: adres.acik_adres.trim(), bina_no: adres.bina_no.trim(), kat: adres.kat.trim(),
            daire: adres.daire.trim(), baslik: adres.baslik.trim() || 'Ev', tarif: adres.tarif.trim(),
          });
        } catch (e) {
          // Mahalle telefonda kalsın: Hesabım → Adreslerim'deki form onunla açılır.
          await kayitMahallesiYaz(secim).catch(() => {});
          Alert.alert('Üyeliğiniz açıldı, adresiniz kaydedilemedi',
            `${e instanceof ApiHatasi ? e.message + ' ' : ''}Adresinizi Hesabım → Adreslerim'den ekleyin.`);
        }
      });
      // Başarılıysa kök düzen (Stack.Protected) kendiliğinden vitrine geçirir.
    } catch (e) {
      if (e instanceof ApiHatasi) {
        setHata(e.message);
        setAlanHatalari(e.alanlar);
        const geri = Math.min(...Object.keys(e.alanlar).map((a) => ALAN_ADIMI[a] ?? 2));
        if (Number.isFinite(geri)) setAdim(geri);
      } else {
        setHata('Beklenmeyen bir sorun oldu.');
      }
      setBekliyor(false);
    }
  };

  const geri = () => (adim > 0 ? setAdim(adim - 1) : router.back());

  return (
    <View style={{ flex: 1 }}>
      <UstCubuk baslik="Üye olun" />
      <FormKaydirma key={adim}>
        <AdimCizgisi adim={adim} />

        {adim === 0 ? (
          <>
            <Girdi ref={s.ref(0)} etiket="Ad soyad" value={adSoyad} onChangeText={setAdSoyad} autoComplete="name"
              textContentType="name" autoCapitalize="words" onSubmitEditing={s.sonraki(0)} hata={alanHatalari.ad_soyad} />
            <Girdi ref={s.ref(1)} etiket="Telefon" onek="+90" value={telefon}
              onChangeText={(t) => setTelefon(t.replace(/\D/g, '').replace(/^0/, '').slice(0, 10))}
              placeholder="532 111 22 33" keyboardType="phone-pad" autoComplete="tel" maxLength={10}
              onSubmitEditing={s.sonraki(1)} ipucu="Numaranız hesabınızdır; girişte bunu yazacaksınız."
              hata={alanHatalari.telefon} />
            <Girdi ref={s.ref(2)} etiket="Şifre" value={sifre} onChangeText={setSifre} secureTextEntry
              autoComplete="new-password" textContentType="newPassword" onSubmitEditing={s.sonraki(2)} hata={alanHatalari.sifre} />
            <Girdi ref={s.ref(3)} etiket="Şifre (tekrar)" value={sifre2} onChangeText={setSifre2} secureTextEntry
              autoComplete="new-password" onSubmitEditing={s.sonraki(3)}
              hata={sifreUyusmuyor ? ['İki şifre aynı değil.'] : undefined} />
            <Girdi ref={s.ref(4)} etiket="E-posta (isteğe bağlı)" value={eposta} onChangeText={setEposta}
              keyboardType="email-address" autoCapitalize="none" autoComplete="email" returnKeyType="done"
              onSubmitEditing={() => adim1Tamam && setAdim(1)} hata={alanHatalari.eposta} />
            {hata ? <Text style={fst.hata}>{hata}</Text> : null}
            <Dugme yazi="İleri" onPress={() => setAdim(1)} kapali={!adim1Tamam} style={{ marginTop: 18 }} />
          </>
        ) : null}

        {adim === 1 ? (
          <>
            <Text style={st.aciklama}>Kuryemizin mahallenize gelip gelmediğini hemen söyleyelim.</Text>
            <MahalleSecici secim={secim} degisti={setSecim} />
            {[...(alanHatalari.il ?? []), ...(alanHatalari.ilce ?? []), ...(alanHatalari.mahalle ?? [])].map((h) => (
              <Text key={h} style={fst.alanHata}>{h}</Text>
            ))}
            {hizmet ? <HizmetKutusu bilgi={hizmet} mahalleTalebi={() => router.push('/mahallem')} /> : null}
            {hata ? <Text style={fst.hata}>{hata}</Text> : null}
            <Dugme yazi="İleri" onPress={() => setAdim(2)} kapali={!adim2Tamam} style={{ marginTop: 18 }} />
            <Dugme yazi="Geri" tur="ikincil" onPress={geri} style={{ marginTop: 10 }} />
          </>
        ) : null}

        {adim === 2 ? (
          <>
            {adresAlinir ? (
              <>
                <Text style={st.aciklama}>
                  {secim.mahalle?.ad} Mahallesi, {secim.ilce?.ad}. Bu adres ilk ve varsayılan adresiniz olur.
                </Text>
                <AdresAlanlari adres={adres} degisti={setAdres} hatalar={alanHatalari} />
              </>
            ) : (
              <Text style={st.aciklama}>
                İlçenizin mahalle listesi henüz yüklü değil; adresinizi gönderim açıldığında ekleyebilirsiniz.
              </Text>
            )}

            <View style={{ marginTop: 16 }}>
              <OnayKutusu secili={kvkk} onPress={() => setKvkk(!kvkk)}>
                <Text style={st.onayYazi}>
                  <Text style={st.onayBag} onPress={() => yasalAc('aydinlatma')}>Aydınlatma metnini</Text> okudum, kişisel verilerimin işlenmesini kabul ediyorum.
                </Text>
              </OnayKutusu>
              {alanHatalari.kvkk_onayi ? <Text style={fst.alanHata}>{alanHatalari.kvkk_onayi.join(' ')}</Text> : null}
              <OnayKutusu secili={kosullar} onPress={() => setKosullar(!kosullar)}>
                <Text style={st.onayYazi}>
                  <Text style={st.onayBag} onPress={() => yasalAc('kullanim')}>Üyelik ve Kullanım Koşulları</Text>'nı okudum, kabul ediyorum.
                </Text>
              </OnayKutusu>
              {alanHatalari.kosullar_onayi ? <Text style={fst.alanHata}>{alanHatalari.kosullar_onayi.join(' ')}</Text> : null}
              <OnayKutusu secili={duyuru} onPress={() => setDuyuru(!duyuru)}>
                <Text style={st.onayYazi}>Kampanya ve indirim bildirimleri almak istiyorum (isteğe bağlı).</Text>
              </OnayKutusu>
            </View>

            {hata ? <Text style={fst.hata}>{hata}</Text> : null}
            <Dugme yazi="Üye ol" onPress={gonder} kapali={!adim3Tamam} bekliyor={bekliyor} style={{ marginTop: 16 }} />
            <Pressable style={st.geri} onPress={geri} disabled={bekliyor}>
              <Text style={st.geriYazi}>Geri</Text>
            </Pressable>
          </>
        ) : null}
      </FormKaydirma>
    </View>
  );
}

const st = StyleSheet.create({
  cizgi: { flexDirection: 'row', gap: 8, marginBottom: 8 },
  cubuk: { height: 4, borderRadius: kose.hap },
  adimAd: { fontFamily: yazi.govdeKalin, fontSize: 12, color: renk.acikGri, marginTop: 6 },
  aciklama: { fontFamily: yazi.govde, fontSize: 14, color: renk.gri, lineHeight: 20, marginTop: 8 },
  onayYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, lineHeight: 20 },
  onayBag: { fontFamily: yazi.govdeKalin, color: renk.bostan, textDecorationLine: 'underline' },
  geri: { minHeight: 48, alignItems: 'center', justifyContent: 'center', marginTop: 6 },
  geriYazi: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.gri },
});
