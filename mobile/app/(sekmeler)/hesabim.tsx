// Hesabım (talimat 05.12-3 §4): kimlik kartı (ad, telefon, üyelik tarihi), satırlar
// (Adreslerim · Siparişlerim · Bilgilerim · Şifre değiştir · kargo kanalındaysa "Mahallenize gelmiyor muyuz?"),
// ayraçtan sonra Çıkış yap (onaylı), yasal metinler ve uygulama sürümü.

import { useCallback, useState } from 'react';
import type { ReactNode } from 'react';
import { Alert, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import Constants from 'expo-constants';
import { useFocusEffect, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../../api/istemci';
import type { SiparisOzet, Uye } from '../../api/turler';
import { Ev, Ileri, Kilit, Kisi, Konum, Liste } from '../../bilesenler/ikonlar';
import { IskeletKutu } from '../../bilesenler/ortak';
import { useOturum } from '../../bilesenler/oturum';
import { YASAL, yasalAc } from '../../bilesenler/yasal';
import { DOKUNMA, kose, renk, yazi } from '../../tema';
import { telefonYaz, tarihYaz } from '../../yardimci';

const AYLAR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];
// "2026-12-05" → "Aralık 2026'dan beri üye". Ek, yılın okunuşundaki son sese göre:
// 0 on'dan · 1 bir'den · 2 iki'den · 3 üç'ten · 4 dört'ten · 5 beş'ten · 6 altı'dan · 7 yedi'den · 8 sekiz'den · 9 dokuz'dan
const YIL_EKI = ['dan', 'den', 'den', 'ten', 'ten', 'ten', 'dan', 'den', 'den', 'dan'];
function uyelikMetni(iso: string) {
  const [yil, ay] = iso.split('-').map(Number);
  return `${AYLAR[ay - 1]} ${yil}'${YIL_EKI[yil % 10]} beri üye`;
}

function Satir({ ikon, yazi: metin, sag, onPress }: { ikon: ReactNode; yazi: string; sag?: string; onPress: () => void }) {
  return (
    <Pressable style={({ pressed }) => [st.satir, pressed && { opacity: 0.7 }]} onPress={onPress} accessibilityRole="button">
      <View style={st.ikon}>{ikon}</View>
      <Text style={st.satirYazi}>{metin}</Text>
      {sag ? <Text style={st.sag} numberOfLines={1}>{sag}</Text> : null}
      <Ileri renk={renk.acikGri} />
    </Pressable>
  );
}

export default function HesabimEkrani() {
  const router = useRouter();
  const ust = useSafeAreaInsets().top;
  const { uye: oturumUyesi, cikisYap } = useOturum();
  const [uye, setUye] = useState<Uye | null>(oturumUyesi);
  const [sonSiparis, setSonSiparis] = useState<SiparisOzet | null | undefined>(undefined);
  const [yenileniyor, setYenileniyor] = useState(false);

  // Adres eklenip, bilgi düzeltilip dönülünce satırlar güncel görünsün.
  const yukle = useCallback(async () => {
    const [b, s] = await Promise.allSettled([api.ben(), api.siparisler()]);
    if (b.status === 'fulfilled') setUye(b.value);
    if (s.status === 'fulfilled') setSonSiparis(s.value[0] ?? null);
  }, []);
  useFocusEffect(useCallback(() => { yukle(); }, [yukle]));

  const cikisOnayi = () =>
    Alert.alert('Çıkmak istediğinize emin misiniz?', 'Yeniden girmek için telefon numaranız ve şifreniz gerekir.', [
      { text: 'Vazgeç', style: 'cancel' },
      { text: 'Çıkış yap', onPress: () => { cikisYap(); } },
    ]);

  const adresler = uye?.adresler ?? [];
  const varsayilan = adresler.find((a) => a.varsayilan);
  const adresSag = adresler.length === 0 ? 'Adres yok'
    : `${varsayilan?.baslik ?? ''}${adresler.length > 1 ? ` · ${adresler.length} adres` : ''}`;
  const siparisSag = sonSiparis === undefined ? undefined : sonSiparis === null ? 'Henüz yok'
    : `${sonSiparis.durum_metni} · ${tarihYaz(sonSiparis.olusturuldu.slice(0, 10))}`;
  // Kargo kanalındaki müşteri: varsayılan adresine kurye gitmiyor (ya da hiç adresi yok).
  const kargoda = !!uye && (!varsayilan || !varsayilan.yerel_teslimat_var);
  const surum = Constants.expoConfig?.version ?? '';

  return (
    <ScrollView
      contentContainerStyle={{ paddingTop: ust + 8, paddingHorizontal: 16, paddingBottom: 28 }}
      refreshControl={<RefreshControl refreshing={yenileniyor} tintColor={renk.bostan} onRefresh={async () => {
        setYenileniyor(true); await yukle(); setYenileniyor(false);
      }} />}
    >
      <Text style={st.baslik}>Hesabım</Text>

      {uye ? (
        <View style={st.kimlik}>
          <Text style={st.ad}>{uye.ad_soyad}</Text>
          <Text style={st.telefon}>{telefonYaz(uye.telefon)}</Text>
          {uye.uye_tarihi ? <Text style={st.tarih}>{uyelikMetni(uye.uye_tarihi)}</Text> : null}
        </View>
      ) : (
        <IskeletKutu h={104} />
      )}

      <View style={st.grup}>
        <Satir ikon={<Konum renk={renk.bostan} />} yazi="Adreslerim" sag={uye ? adresSag : undefined}
          onPress={() => router.push('/adresler')} />
        <View style={st.ayrac} />
        <Satir ikon={<Liste boyut={22} renk={renk.bostan} />} yazi="Siparişlerim" sag={siparisSag}
          onPress={() => router.navigate('/siparisler')} />
        <View style={st.ayrac} />
        <Satir ikon={<Kisi boyut={22} renk={renk.bostan} />} yazi="Bilgilerim" onPress={() => router.push('/bilgilerim')} />
        <View style={st.ayrac} />
        <Satir ikon={<Kilit renk={renk.bostan} />} yazi="Şifre değiştir" onPress={() => router.push('/sifre')} />
        {kargoda ? (
          <>
            <View style={st.ayrac} />
            <Satir ikon={<Ev renk={renk.harman} />} yazi="Mahallenize gelmiyor muyuz?" onPress={() => router.push('/mahallem')} />
          </>
        ) : null}
      </View>

      <View style={st.ayracKalin} />

      <Pressable style={({ pressed }) => [st.cikis, pressed && { opacity: 0.7 }]} onPress={cikisOnayi} accessibilityRole="button">
        <Text style={st.cikisYazi}>Çıkış yap</Text>
      </Pressable>

      <View style={st.yasal}>
        {(['mesafeli', 'iade', 'gizlilik', 'kullanim'] as const).map((k) => (
          <Pressable key={k} onPress={() => yasalAc(k)} style={st.yasalBag} accessibilityRole="link">
            <Text style={st.yasalYazi}>{YASAL[k].ad}</Text>
          </Pressable>
        ))}
      </View>
      <Text style={st.surum}>Bostanhane {surum}</Text>
      {/* Play ve App Store şartı: hesap uygulamanın içinden silinebilmeli. */}
      <Pressable onPress={() => router.push('/hesap-sil')} style={st.silBag} accessibilityRole="button">
        <Text style={st.silYazi}>Hesabımı sil</Text>
      </Pressable>
    </ScrollView>
  );
}

const st = StyleSheet.create({
  baslik: { fontFamily: yazi.baslik, fontSize: 28, color: renk.koyu, marginBottom: 12 },
  kimlik: {
    backgroundColor: '#EFE9DA', borderRadius: kose.kart, paddingHorizontal: 18, paddingVertical: 16, marginBottom: 14,
  },
  ad: { fontFamily: yazi.baslik, fontSize: 22, color: renk.koyu },
  telefon: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.koyu, marginTop: 6, fontVariant: ['tabular-nums'] },
  tarih: { fontFamily: yazi.govde, fontSize: 14, color: renk.gri, marginTop: 4 },
  grup: { backgroundColor: renk.beyaz, borderRadius: kose.kart, borderWidth: 1, borderColor: renk.cizgi, paddingHorizontal: 14 },
  satir: { flexDirection: 'row', alignItems: 'center', minHeight: DOKUNMA + 12, gap: 12 },
  ikon: { width: 24, alignItems: 'center' },
  satirYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.koyu },
  sag: { flex: 1, textAlign: 'right', fontFamily: yazi.govde, fontSize: 13, color: renk.gri },
  ayrac: { height: 1, backgroundColor: renk.cizgi, marginLeft: 36 },
  ayracKalin: { height: 1, backgroundColor: renk.cizgi, marginVertical: 20 },
  cikis: {
    minHeight: 52, borderRadius: kose.hap, borderWidth: 1, borderColor: renk.cizgi, backgroundColor: renk.beyaz,
    alignItems: 'center', justifyContent: 'center',
  },
  cikisYazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.gri },
  yasal: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', marginTop: 18 },
  yasalBag: { minHeight: 36, justifyContent: 'center', paddingHorizontal: 8 },
  yasalYazi: { fontFamily: yazi.govde, fontSize: 12, color: renk.gri, textDecorationLine: 'underline' },
  surum: { fontFamily: yazi.govde, fontSize: 11, color: renk.acikGri, textAlign: 'center', marginTop: 8 },
  silBag: { alignSelf: 'center', minHeight: 44, justifyContent: 'center', paddingHorizontal: 12, marginTop: 6 },
  silYazi: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri },
});
