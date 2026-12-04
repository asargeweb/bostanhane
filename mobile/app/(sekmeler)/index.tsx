// Vitrin (Tezgâh): kesim şeridi → başlık → kategoriler → ürünler → sepet çubuğu.
// Geri sayım sunucunun verdiği `kalan_saniye`'den yürür; telefonun saati yanlış olabilir.

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View,
} from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiHatasi } from '../../api/istemci';
import type { Sepet, Teslimat, Urun, Vitrin } from '../../api/turler';
import { Ara, Findik, Kavanoz, Kutu, Sut, Yaprak } from '../../bilesenler/ikonlar';
import { DOKUNMA, kose, renk, yazi } from '../../tema';
import { buyukHarf, paraYaz, sureYaz, tarihYaz } from '../../yardimci';

// Ürün görseli henüz yok (nesne deposu kurulmadı): kategoriye göre çizgi ikon.
function KategoriIkonu({ slug, boyut = 28 }: { slug: string; boyut?: number }) {
  const r = renk.bostan;
  if (/yumurta|sut|gunluk/.test(slug)) return <Sut boyut={boyut} renk={r} />;
  if (/sebze|meyve|yesillik/.test(slug)) return <Yaprak boyut={boyut} renk={r} />;
  if (/yoresel|bal|recel/.test(slug)) return <Kavanoz boyut={boyut} renk={r} />;
  if (/kuruyemis|bakliyat|kuru/.test(slug)) return <Findik boyut={boyut} renk={r} />;
  return <Kutu boyut={boyut} renk={r} />;
}

// -- kesim şeridi ------------------------------------------------------------------
function KesimSeridi({ teslimat, alinan }: { teslimat: Teslimat; alinan: number }) {
  // Sunucudan gelen kalan süre, cevabın alındığı andan beri geçen süre kadar azaltılır.
  const [simdi, setSimdi] = useState(Date.now());
  useEffect(() => {
    const zamanlayici = setInterval(() => setSimdi(Date.now()), 30_000);
    return () => clearInterval(zamanlayici);
  }, []);
  const kalan = teslimat.kalan_saniye - Math.floor((simdi - alinan) / 1000);
  return (
    <View style={s.serit}>
      <Text style={s.seritUst}>
        {buyukHarf(`${teslimat.mahalle} · ${tarihYaz(teslimat.tarih, teslimat.gun_adi)}`)}
      </Text>
      <Text style={s.seritAna}>
        {kalan > 0 ? `Kesime ${sureYaz(kalan)} kaldı` : 'Bu günün kesimi geçti'}
      </Text>
    </View>
  );
}

function BilgiSeridi({ ust, ana, uyari }: { ust: string; ana: string; uyari?: boolean }) {
  return (
    <View style={[s.serit, uyari && { backgroundColor: renk.harman }]}>
      <Text style={s.seritUst}>{ust}</Text>
      <Text style={[s.seritAna, { fontSize: 18 }]}>{ana}</Text>
    </View>
  );
}

// -- ürün kartı ----------------------------------------------------------------------
function UrunKarti({ urun, onPress }: { urun: Urun; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [s.urun, !urun.stokta && { opacity: 0.55 }, pressed && { opacity: 0.8 }]}>
      <View style={s.urunGorsel}>
        <KategoriIkonu slug={urun.kategori.slug} boyut={40} />
      </View>
      <View style={s.rozetler}>
        {urun.taze_mi && urun.tazelik_metni ? (
          <View style={[s.rozet, { backgroundColor: renk.yesilZemin }]}>
            <Text style={[s.rozetYazi, { color: renk.bostan }]}>{urun.tazelik_metni}</Text>
          </View>
        ) : null}
        {urun.kargoya_uygun ? (
          <View style={[s.rozet, { backgroundColor: renk.sariZemin }]}>
            <Text style={[s.rozetYazi, { color: renk.harman }]}>KARGOYA UYGUN</Text>
          </View>
        ) : null}
      </View>
      <Text style={s.urunAd} numberOfLines={2}>{urun.ad}</Text>
      <Text style={s.urunFiyat}>
        {paraYaz(urun.fiyat)}
        <Text style={s.urunBirim}> / {urun.birim_kisa || urun.birim}</Text>
      </Text>
      {!urun.stokta && urun.etiket ? <Text style={s.urunEtiket}>{urun.etiket}</Text> : null}
    </Pressable>
  );
}

// -- yükleniyor: iskelet kutular ------------------------------------------------------
function Iskelet() {
  const kutu = (h: number, w: number | `${number}%` = '100%') => (
    <View style={{ height: h, width: w, backgroundColor: renk.cizgi, borderRadius: kose.kart, marginBottom: 12 }} />
  );
  return (
    <View style={{ padding: 16 }}>
      {kutu(76)}
      {kutu(28, '60%')}
      <View style={s.izgara}>{[0, 1, 2, 3].map((i) => <View key={i} style={s.yarim}>{kutu(72)}</View>)}</View>
      <View style={s.izgara}>{[0, 1, 2, 3].map((i) => <View key={i} style={s.yarim}>{kutu(190)}</View>)}</View>
    </View>
  );
}

// ==========================================================================
export default function VitrinEkrani() {
  const router = useRouter();
  const ust = useSafeAreaInsets().top;
  const [vitrin, setVitrin] = useState<Vitrin | null>(null);
  const [sepet, setSepet] = useState<Sepet | null>(null);
  const [hata, setHata] = useState('');
  const [yenileniyor, setYenileniyor] = useState(false);
  const [kategori, setKategori] = useState<string | null>(null);
  const [aramaAcik, setAramaAcik] = useState(false);
  const [arama, setArama] = useState('');
  const alinan = useRef(Date.now());

  const yukle = useCallback(async () => {
    try {
      const [v, sp] = await Promise.all([api.vitrin(), api.sepet().catch(() => null)]);
      alinan.current = Date.now();
      setVitrin(v);
      setSepet(sp);
      setHata('');
    } catch (e) {
      setHata(e instanceof ApiHatasi ? e.message : 'Beklenmeyen bir sorun oldu.');
    }
  }, []);

  // Sekmeye her dönüşte tazele: sepet başka ekranda değişmiş olabilir, kesim süresi ilerlemiştir.
  useFocusEffect(useCallback(() => { yukle(); }, [yukle]));

  const yenile = async () => {
    setYenileniyor(true);
    await yukle();
    setYenileniyor(false);
  };

  const gorunen = useMemo(() => {
    if (!vitrin) return [];
    const aranan = arama.trim().toLocaleLowerCase('tr-TR');
    return vitrin.urunler.filter((u) =>
      (!kategori || u.kategori.slug === kategori)
      && (!aranan || u.ad.toLocaleLowerCase('tr-TR').includes(aranan)));
  }, [vitrin, kategori, arama]);

  if (!vitrin && !hata) return <View style={{ flex: 1, paddingTop: ust }}><Iskelet /></View>;

  if (!vitrin) {
    return (
      <View style={[s.ortala, { paddingTop: ust }]}>
        <Text style={s.hataYazi}>{hata}</Text>
        <Pressable style={s.tekrarDugme} onPress={yukle}>
          <Text style={s.tekrarYazi}>Tekrar dene</Text>
        </Pressable>
      </View>
    );
  }

  const kalemSayisi = sepet?.kalemler.length ?? 0;

  return (
    <View style={{ flex: 1 }}>
      <ScrollView
        contentContainerStyle={{ paddingTop: ust, paddingBottom: kalemSayisi ? 96 : 24 }}
        refreshControl={<RefreshControl refreshing={yenileniyor} onRefresh={yenile} tintColor={renk.bostan} />}
        keyboardShouldPersistTaps="handled"
      >
        <View style={{ paddingHorizontal: 16, paddingTop: 8 }}>
          {vitrin.kanal === 'kargo' ? (
            <BilgiSeridi uyari ust="KARGO" ana="Mahallenize kurye gitmiyor; kargoya uygun ürünler listelenir." />
          ) : vitrin.teslimat ? (
            <KesimSeridi teslimat={vitrin.teslimat} alinan={alinan.current} />
          ) : !vitrin.adres_var ? (
            <BilgiSeridi ust="TESLİMAT" ana="Teslim günü için adresinizi ekleyin." />
          ) : (
            <BilgiSeridi ust="TESLİMAT" ana="Açık teslim günü şu an yok." />
          )}

          {vitrin.deneme_modu ? (
            <Text style={s.deneme}>Deneme modu: verilen siparişler gerçek değildir, karttan para çekilmez.</Text>
          ) : null}

          <View style={s.baslikSatir}>
            <View style={{ flex: 1 }}>
              <Text style={s.baslik}>Bostanhane</Text>
              <Text style={s.altBaslik}>Taze ürün o sabah hazırlanır, depoda beklemez</Text>
            </View>
            <Pressable
              style={s.araDugme}
              onPress={() => { setAramaAcik(!aramaAcik); if (aramaAcik) setArama(''); }}
              accessibilityLabel="Ürün ara"
            >
              <Ara renk={renk.bostan} />
            </Pressable>
          </View>

          {aramaAcik ? (
            <TextInput
              style={s.aramaKutu}
              value={arama}
              onChangeText={setArama}
              placeholder="Ürün adı yazın"
              placeholderTextColor={renk.acikGri}
              autoFocus
            />
          ) : null}

          <Text style={s.bolum}>KATEGORİLER</Text>
          <View style={s.izgara}>
            {vitrin.kategoriler.map((k) => {
              const secili = kategori === k.slug;
              return (
                <Pressable
                  key={k.slug}
                  style={[s.yarim, s.kategori, secili && { borderColor: renk.bostan, backgroundColor: renk.yesilZemin }]}
                  onPress={() => setKategori(secili ? null : k.slug)}
                >
                  <KategoriIkonu slug={k.slug} />
                  <View style={{ flex: 1, marginLeft: 10 }}>
                    <Text style={s.kategoriAd} numberOfLines={1}>{k.ad}</Text>
                    <Text style={s.kategoriAlt}>{k.urun_sayisi} ürün</Text>
                  </View>
                </Pressable>
              );
            })}
          </View>

          <Text style={s.bolum}>BU HAFTA TEZGÂHTA</Text>
          {gorunen.length === 0 ? (
            <Text style={s.bos}>Bu seçimde ürün yok.</Text>
          ) : (
            <View style={s.izgara}>
              {gorunen.map((u) => (
                <View key={u.slug} style={s.yarim}>
                  <UrunKarti urun={u} onPress={() => router.push({ pathname: '/urun/[slug]', params: { slug: u.slug } })} />
                </View>
              ))}
            </View>
          )}
        </View>
      </ScrollView>

      {kalemSayisi > 0 ? (
        <Pressable style={s.sepetCubuk} onPress={() => router.push('/sepet')}>
          <Text style={s.sepetYazi}>{kalemSayisi} ürün · sepete git</Text>
          <Text style={s.sepetTutar}>{paraYaz(sepet!.toplam)}</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  ortala: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24 },
  hataYazi: { fontFamily: yazi.govde, fontSize: 16, color: renk.koyu, textAlign: 'center' },
  tekrarDugme: {
    marginTop: 16, minHeight: DOKUNMA, paddingHorizontal: 24, borderRadius: kose.hap,
    backgroundColor: renk.bostan, justifyContent: 'center',
  },
  tekrarYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.beyaz },

  serit: { backgroundColor: renk.bostan, borderRadius: kose.kart, paddingVertical: 14, paddingHorizontal: 18 },
  seritUst: { fontFamily: yazi.govdeKalin, fontSize: 12, letterSpacing: 1, color: renk.krem, opacity: 0.85 },
  seritAna: { fontFamily: yazi.baslik, fontSize: 22, color: renk.beyaz, marginTop: 4 },
  deneme: {
    fontFamily: yazi.govde, fontSize: 13, color: renk.harman, backgroundColor: renk.sariZemin,
    borderRadius: kose.kart, padding: 10, marginTop: 10,
  },

  baslikSatir: { flexDirection: 'row', alignItems: 'center', marginTop: 20 },
  baslik: { fontFamily: yazi.baslik, fontSize: 28, color: renk.koyu },
  altBaslik: { fontFamily: yazi.govde, fontSize: 14, color: renk.gri, marginTop: 2 },
  araDugme: {
    width: DOKUNMA, height: DOKUNMA, borderRadius: kose.hap, backgroundColor: renk.beyaz,
    borderWidth: 1, borderColor: renk.cizgi, alignItems: 'center', justifyContent: 'center', marginLeft: 12,
  },
  aramaKutu: {
    marginTop: 12, minHeight: DOKUNMA, backgroundColor: renk.beyaz, borderWidth: 1, borderColor: renk.cizgi,
    borderRadius: kose.hap, paddingHorizontal: 16, fontFamily: yazi.govde, fontSize: 16, color: renk.koyu,
  },

  bolum: { fontFamily: yazi.govdeKalin, fontSize: 12, letterSpacing: 1.2, color: renk.gri, marginTop: 24, marginBottom: 10 },
  izgara: { flexDirection: 'row', flexWrap: 'wrap', marginHorizontal: -6 },
  yarim: { width: '50%', paddingHorizontal: 6, marginBottom: 12 },
  kategori: {
    flexDirection: 'row', alignItems: 'center', minHeight: 64, backgroundColor: renk.beyaz,
    borderWidth: 1, borderColor: renk.cizgi, borderRadius: kose.kart, padding: 12,
  },
  kategoriAd: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.koyu },
  kategoriAlt: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri, marginTop: 1 },

  urun: { backgroundColor: renk.beyaz, borderRadius: kose.kart, borderWidth: 1, borderColor: renk.cizgi, padding: 10 },
  urunGorsel: {
    height: 96, borderRadius: 10, backgroundColor: renk.yesilZemin, alignItems: 'center', justifyContent: 'center',
  },
  rozetler: { flexDirection: 'row', flexWrap: 'wrap', marginTop: 8, gap: 4 },
  rozet: { borderRadius: kose.hap, paddingHorizontal: 8, paddingVertical: 3 },
  rozetYazi: { fontFamily: yazi.govdeKalin, fontSize: 10.5 },
  urunAd: { fontFamily: yazi.govdeKalin, fontSize: 15, color: renk.koyu, marginTop: 6 },
  urunFiyat: { fontFamily: yazi.baslik, fontSize: 16, color: renk.bostan, marginTop: 4 },
  urunBirim: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri },
  urunEtiket: { fontFamily: yazi.govdeKalin, fontSize: 12, color: renk.harman, marginTop: 4 },
  bos: { fontFamily: yazi.govde, fontSize: 15, color: renk.gri, paddingVertical: 12 },

  sepetCubuk: {
    position: 'absolute', left: 16, right: 16, bottom: 12, minHeight: 56, borderRadius: kose.hap,
    backgroundColor: renk.bostan, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between',
    paddingHorizontal: 22,
  },
  sepetYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.beyaz },
  sepetTutar: { fontFamily: yazi.baslik, fontSize: 17, color: renk.beyaz },
});
