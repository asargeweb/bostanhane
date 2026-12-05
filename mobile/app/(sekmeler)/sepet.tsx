// Sepet: kalemler → eşik çubuğu → provizyon kutusu (tartılı varsa) → teslimat (adres + gün)
// → özet → iki yasal onay → "Siparişi ver".
// Kurallar sunucuda (Sepet.siparise_hazir_mi): düğme sunucu "hazır" demedikçe açılmaz,
// engel cümlesi olduğu gibi gösterilir.

import { useCallback, useState } from 'react';
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiHatasi } from '../../api/istemci';
import { yasalAc } from '../../bilesenler/yasal';
import type { Adres, Sepet, SepetKalemi } from '../../api/turler';
import { Arti, Cop, Eksi } from '../../bilesenler/ikonlar';
import { Dugme, HataEkrani, IskeletKutu, OnayKutusu } from '../../bilesenler/ortak';
import { DOKUNMA, kose, renk, yazi } from '../../tema';
import { miktarGonder, paraYaz, sayi, tarihYaz } from '../../yardimci';

const hataMetni = (e: unknown) => (e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.');

function KalemSatiri({ kalem, degistir, kilitli }: {
  kalem: SepetKalemi;
  degistir: (kalem: SepetKalemi, yeni: number) => void;
  kilitli: boolean;
}) {
  const adim = sayi(kalem.urun.satis_adimi) || 1;
  const miktar = sayi(kalem.miktar);
  const azalt = () => degistir(kalem, Math.max(0, Math.round(miktar / adim - 1) * adim));
  const artir = () => degistir(kalem, Math.round(miktar / adim + 1) * adim);
  return (
    <View style={st.kalem}>
      <View style={{ flex: 1 }}>
        <Text style={st.kalemAd}>{kalem.urun.ad}</Text>
        <Text style={st.kalemAlt}>
          {kalem.miktar_metni} · {paraYaz(kalem.birim_fiyat)}/{kalem.urun.birim_kisa}
        </Text>
        {!kalem.uygun ? <Text style={st.kalemUyari}>Bu ürün şu an satışta değil; çıkarın.</Text> : null}
        <Text style={st.kalemTutar}>{kalem.urun.tartili_mi ? 'yaklaşık ' : ''}{paraYaz(kalem.tutar)}</Text>
      </View>
      <View style={st.kalemDugmeler}>
        <Pressable style={st.kucukDugme} disabled={kilitli} onPress={azalt}
          accessibilityLabel={miktar <= adim ? 'Sepetten çıkar' : 'Azalt'}>
          {miktar <= adim ? <Cop renk={renk.hata} /> : <Eksi renk={renk.bostan} />}
        </Pressable>
        <Pressable style={st.kucukDugme} disabled={kilitli} onPress={artir} accessibilityLabel="Artır">
          <Arti renk={renk.bostan} />
        </Pressable>
      </View>
    </View>
  );
}

/** Minimum sepete ya da ücretsiz teslimata ne kadar kaldığını gösteren çubuk. */
function EsikCubugu({ sepet }: { sepet: Sepet }) {
  const ara = sayi(sepet.ara_toplam);
  let oran = 1;
  let metin = sayi(sepet.teslimat_ucreti) === 0 ? 'Teslimat ücretsiz.' : '';
  let renkCubuk: string = renk.filiz;
  if (sepet.eksik_tutar) {
    oran = ara / (ara + sayi(sepet.eksik_tutar));
    metin = `Sipariş için ${paraYaz(sepet.eksik_tutar)} daha ekleyin.`;
    renkCubuk = renk.harman;
  } else if (sepet.ucretsize_kalan) {
    oran = ara / (ara + sayi(sepet.ucretsize_kalan));
    metin = `${paraYaz(sepet.ucretsize_kalan)} daha eklerseniz teslimat ücretsiz.`;
  }
  if (!metin) return null;
  return (
    <View style={st.esik}>
      <Text style={st.esikYazi}>{metin}</Text>
      <View style={st.esikZemin}>
        <View style={[st.esikDolu, { width: `${Math.min(100, Math.max(4, oran * 100))}%`, backgroundColor: renkCubuk }]} />
      </View>
    </View>
  );
}

function Secenek({ secili, baslik, alt, onPress, kilitli }: {
  secili: boolean; baslik: string; alt?: string; onPress: () => void; kilitli: boolean;
}) {
  return (
    <Pressable style={[st.secenek, secili && st.secenekSecili]} onPress={onPress} disabled={kilitli}
      accessibilityRole="radio" accessibilityState={{ selected: secili }}>
      <View style={[st.radyo, secili && { borderColor: renk.bostan }]}>
        {secili ? <View style={st.radyoIc} /> : null}
      </View>
      <View style={{ flex: 1 }}>
        <Text style={st.secenekBaslik}>{baslik}</Text>
        {alt ? <Text style={st.secenekAlt}>{alt}</Text> : null}
      </View>
    </Pressable>
  );
}

function saatYaz(iso: string) {
  // "2026-12-08T18:00:00+03:00" → "18.00". Sunucu yerel saati yazıyor; saat dilimine çevrilmiyor.
  const m = /T(\d{2}):(\d{2})/.exec(iso);
  return m ? `${m[1]}.${m[2]}` : '';
}

// ==========================================================================
export default function SepetEkrani() {
  const router = useRouter();
  const ust = useSafeAreaInsets().top;
  const [sepet, setSepet] = useState<Sepet | null>(null);
  const [adresler, setAdresler] = useState<Adres[]>([]);
  const [hata, setHata] = useState('');
  const [islemHatasi, setIslemHatasi] = useState('');
  const [kilitli, setKilitli] = useState(false);
  const [yenileniyor, setYenileniyor] = useState(false);
  const [onBilgi, setOnBilgi] = useState(false);
  const [mesafeli, setMesafeli] = useState(false);

  const yukle = useCallback(async () => {
    try {
      const [sp, ben] = await Promise.all([api.sepet(), api.ben()]);
      setSepet(sp);
      setAdresler(ben.adresler ?? []);
      setHata('');
    } catch (e) {
      setHata(hataMetni(e));
    }
  }, []);

  useFocusEffect(useCallback(() => { yukle(); }, [yukle]));

  // Her değişiklikten sonra sunucunun döndürdüğü sepet ekrana yazılır; toplamı telefonda hesaplamıyoruz.
  const islem = async (is: () => Promise<Sepet>) => {
    setKilitli(true);
    setIslemHatasi('');
    try {
      setSepet(await is());
    } catch (e) {
      setIslemHatasi(hataMetni(e));
    } finally {
      setKilitli(false);
    }
  };

  const miktarDegistir = (kalem: SepetKalemi, yeni: number) =>
    islem(() => (yeni <= 0 ? api.kalemSil(kalem.id) : api.kalemMiktar(kalem.id, miktarGonder(yeni))));

  const siparisVer = async () => {
    setKilitli(true);
    setIslemHatasi('');
    try {
      const siparis = await api.siparisVer();
      setOnBilgi(false);
      setMesafeli(false);
      router.push({ pathname: '/siparis/[numara]', params: { numara: siparis.numara, yeni: '1' } });
    } catch (e) {
      setIslemHatasi(hataMetni(e));
      yukle();
    } finally {
      setKilitli(false);
    }
  };

  const yenile = async () => {
    setYenileniyor(true);
    await yukle();
    setYenileniyor(false);
  };

  if (!sepet) {
    return (
      <View style={{ flex: 1, paddingTop: ust }}>
        {hata ? <HataEkrani mesaj={hata} tekrar={yukle} /> : (
          <View style={{ padding: 16 }}>
            <IskeletKutu h={34} w="40%" />
            <IskeletKutu h={84} />
            <IskeletKutu h={84} />
            <IskeletKutu h={120} />
            <IskeletKutu h={160} />
          </View>
        )}
      </View>
    );
  }

  if (sepet.kalemler.length === 0) {
    return (
      <View style={[st.bosEkran, { paddingTop: ust }]}>
        <Text style={st.baslik}>Sepetiniz boş</Text>
        <Text style={st.bosYazi}>Tezgâhtaki ürünlere göz atın; kesim saatine kadar sepete ekleyebilirsiniz.</Text>
        <Dugme yazi="Tezgâha dön" onPress={() => router.navigate('/')} style={{ marginTop: 20, alignSelf: 'stretch' }} />
      </View>
    );
  }

  const verilebilir = sepet.siparise_hazir && onBilgi && mesafeli;

  return (
    <ScrollView
      contentContainerStyle={{ paddingTop: ust + 8, paddingHorizontal: 16, paddingBottom: 32 }}
      refreshControl={<RefreshControl refreshing={yenileniyor} onRefresh={yenile} tintColor={renk.bostan} />}
    >
      <Text style={st.baslik}>Sepet</Text>

      <View style={st.blok}>
        {sepet.kalemler.map((k) => (
          <KalemSatiri key={k.id} kalem={k} degistir={miktarDegistir} kilitli={kilitli} />
        ))}
      </View>

      <EsikCubugu sepet={sepet} />

      {sepet.tartili_var ? (
        // Provizyon sepette anlatılır, ödeme ekranında değil (CLAUDE.md §7).
        <View style={st.provizyon}>
          <Text style={st.blokBaslik}>Tartılı ürünlerde ödeme nasıl olur?</Text>
          <Text style={st.provizyonYazi}>
            Sipariş verirken kartınızdan para çekilmez; tartılı ürünlerin tahmini tutarından biraz fazlası
            bloke edilir. Teslim sabahı ürünler tartılır, yalnızca gerçek tutar çekilir, kalan blokaj
            serbest bırakılır.
          </Text>
          <View style={st.satir}><Text style={st.satirSol}>Tahmini toplam</Text><Text style={st.satirSag}>{paraYaz(sepet.toplam)}</Text></View>
          <View style={st.satir}><Text style={st.satirSol}>Kartta bloke edilecek</Text><Text style={[st.satirSag, { fontFamily: yazi.govdeKalin }]}>{paraYaz(sepet.provizyon_tutari)}</Text></View>
        </View>
      ) : null}

      <Text style={st.bolum}>TESLİMAT</Text>
      <View style={st.blok}>
        {adresler.length === 0 ? (
          <>
            <Text style={st.bilgi}>Teslim günü adresinizin mahallesinden gelir. Önce bir adres ekleyin.</Text>
            <Dugme yazi="Adres ekle" tur="ikincil" onPress={() => router.push({ pathname: '/adres/[id]', params: { id: 'yeni', sepet: '1' } })} style={{ marginTop: 10 }} />
          </>
        ) : (
          <>
            <Text style={st.altBolum}>Adres</Text>
            {adresler.map((a) => (
              <Secenek key={a.id} kilitli={kilitli}
                secili={sepet.adres?.id === a.id}
                baslik={`${a.baslik} · ${a.mahalle.ad}`}
                alt={a.yerel_teslimat_var ? undefined : 'Kurye gitmiyor; kargo açılınca'}
                onPress={() => islem(() => api.teslimatSec({ adres_id: a.id }))} />
            ))}
            {sepet.adres ? (
              <>
                <Text style={[st.altBolum, { marginTop: 12 }]}>Teslim günü</Text>
                {sepet.secilebilir_gunler.length === 0 ? (
                  <Text style={st.bilgi}>Bu adrese şu an yerel teslimat yok.</Text>
                ) : sepet.secilebilir_gunler.map((g) => (
                  <Secenek key={g.takvim_id} kilitli={kilitli}
                    secili={sepet.teslimat?.takvim_id === g.takvim_id}
                    baslik={tarihYaz(g.tarih, g.gun_adi)}
                    alt={`Sipariş ${tarihYaz(g.kesim_zamani.slice(0, 10))} ${saatYaz(g.kesim_zamani)}'e kadar`}
                    onPress={() => islem(() => api.teslimatSec({ teslim_takvimi_id: g.takvim_id }))} />
                ))}
              </>
            ) : null}
            <Pressable style={st.baglanti} onPress={() => router.push({ pathname: '/adres/[id]', params: { id: 'yeni', sepet: '1' } })}>
              <Text style={st.baglantiYazi}>Yeni adres ekle</Text>
            </Pressable>
          </>
        )}
      </View>

      <Text style={st.bolum}>ÖZET</Text>
      <View style={st.blok}>
        <View style={st.satir}><Text style={st.satirSol}>Ürünler</Text><Text style={st.satirSag}>{paraYaz(sepet.ara_toplam)}</Text></View>
        <View style={st.satir}>
          <Text style={st.satirSol}>Teslimat</Text>
          <Text style={st.satirSag}>{sayi(sepet.teslimat_ucreti) ? paraYaz(sepet.teslimat_ucreti) : 'Ücretsiz'}</Text>
        </View>
        <View style={[st.satir, st.toplamSatir]}>
          <Text style={st.toplamYazi}>Toplam{sepet.tartili_var ? ' (tahmini)' : ''}</Text>
          <Text style={st.toplamYazi}>{paraYaz(sepet.toplam)}</Text>
        </View>

        <View style={{ marginTop: 12 }}>
          <OnayKutusu secili={onBilgi} onPress={() => setOnBilgi(!onBilgi)}>
            <Text style={st.onayYazi}>
              <Text style={st.onayBag} onPress={() => yasalAc('onBilgi')}>Ön Bilgilendirme Formu</Text>'nu okudum.
            </Text>
          </OnayKutusu>
          <OnayKutusu secili={mesafeli} onPress={() => setMesafeli(!mesafeli)}>
            <Text style={st.onayYazi}>
              <Text style={st.onayBag} onPress={() => yasalAc('mesafeli')}>Mesafeli Satış Sözleşmesi</Text>'ni kabul ediyorum.
            </Text>
          </OnayKutusu>
        </View>

        {!sepet.siparise_hazir && sepet.engel ? <Text style={st.engel}>{sepet.engel}</Text> : null}
        {islemHatasi ? <Text style={st.engel}>{islemHatasi}</Text> : null}

        <Dugme yazi="Siparişi ver" onPress={siparisVer} kapali={!verilebilir} bekliyor={kilitli} style={{ marginTop: 14 }} />
      </View>
    </ScrollView>
  );
}

const st = StyleSheet.create({
  baslik: { fontFamily: yazi.baslik, fontSize: 28, color: renk.koyu, marginBottom: 12 },
  bosEkran: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24 },
  bosYazi: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri, textAlign: 'center', lineHeight: 22 },
  bolum: { fontFamily: yazi.govdeKalin, fontSize: 12, letterSpacing: 1.2, color: renk.gri, marginTop: 22, marginBottom: 8 },
  altBolum: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.koyu, marginBottom: 6 },
  blok: { backgroundColor: renk.beyaz, borderRadius: kose.kart, borderWidth: 1, borderColor: renk.cizgi, padding: 14 },
  blokBaslik: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.koyu },

  kalem: { flexDirection: 'row', alignItems: 'center', paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: renk.krem },
  kalemAd: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.koyu },
  kalemAlt: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri, marginTop: 2 },
  kalemUyari: { fontFamily: yazi.govdeKalin, fontSize: 13, color: renk.hata, marginTop: 2 },
  kalemTutar: { fontFamily: yazi.baslik, fontSize: 15, color: renk.bostan, marginTop: 4 },
  kalemDugmeler: { flexDirection: 'row', gap: 8, marginLeft: 8 },
  kucukDugme: {
    width: DOKUNMA, height: DOKUNMA, borderRadius: kose.hap, backgroundColor: renk.yesilZemin,
    alignItems: 'center', justifyContent: 'center',
  },

  esik: { marginTop: 12 },
  esikYazi: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.koyu, marginBottom: 6 },
  esikZemin: { height: 8, borderRadius: kose.hap, backgroundColor: renk.cizgi, overflow: 'hidden' },
  esikDolu: { height: 8, borderRadius: kose.hap },

  provizyon: { marginTop: 14, padding: 14, borderRadius: kose.kart, backgroundColor: renk.sariZemin },
  provizyonYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, marginTop: 6, marginBottom: 8, lineHeight: 20 },

  satir: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 4 },
  satirSol: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri },
  satirSag: { fontFamily: yazi.govde, fontSize: 15, color: renk.koyu },
  toplamSatir: { borderTopWidth: 1, borderTopColor: renk.cizgi, marginTop: 6, paddingTop: 10 },
  toplamYazi: { fontFamily: yazi.baslik, fontSize: 19, color: renk.koyu },

  bilgi: { fontFamily: yazi.govde, fontSize: 14, color: renk.gri, lineHeight: 20 },
  secenek: {
    flexDirection: 'row', alignItems: 'center', minHeight: 52, borderRadius: 12, borderWidth: 1,
    borderColor: renk.cizgi, paddingHorizontal: 12, paddingVertical: 8, marginBottom: 8,
  },
  secenekSecili: { borderColor: renk.bostan, backgroundColor: renk.yesilZemin },
  radyo: {
    width: 22, height: 22, borderRadius: 11, borderWidth: 1.5, borderColor: renk.acikGri,
    alignItems: 'center', justifyContent: 'center', marginRight: 12,
  },
  radyoIc: { width: 12, height: 12, borderRadius: 6, backgroundColor: renk.bostan },
  secenekBaslik: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.koyu },
  secenekAlt: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri, marginTop: 1 },
  baglanti: { minHeight: DOKUNMA, justifyContent: 'center' },
  baglantiYazi: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.bostan },

  onayYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, lineHeight: 20 },
  onayBag: { fontFamily: yazi.govdeKalin, color: renk.bostan, textDecorationLine: 'underline' },
  engel: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.hata, marginTop: 10, lineHeight: 20 },
});
