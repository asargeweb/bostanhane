// Kurye · Kod okutma: müşterinin telefonundaki QR kameradan okunur, sunucuya teslim koduyla gider.
// Kod tutarsa teslim o anda kesinleşir (müşteri onayı beklenmez). Tutmazsa teslim kaydedilmez:
// yanlış kapı ya da yanlış paket olabilir; kurye yeniden okutur.

import { useRef, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../../../api/istemci';
import { hataMetni } from '../../../bilesenler/kurye';
import { Dugme, UstCubuk } from '../../../bilesenler/ortak';
import { kose, renk, yazi } from '../../../tema';

export default function KodOkutEkrani() {
  const router = useRouter();
  const { numara } = useLocalSearchParams<{ numara: string }>();
  const alt = useSafeAreaInsets().bottom;
  const [izin, izinIste] = useCameraPermissions();
  const [durum, setDurum] = useState<'okuyor' | 'gonderiyor' | 'tamam' | 'hata'>('okuyor');
  const [hata, setHata] = useState('');
  // Kamera aynı kodu saniyede birkaç kez bildirir; ilkinden sonrası yok sayılır.
  const kilit = useRef(false);

  const okundu = async ({ data }: { data: string }) => {
    if (kilit.current) return;
    kilit.current = true;
    setDurum('gonderiyor');
    try {
      await api.kuryeTeslim(numara, data.trim());
      setDurum('tamam');
    } catch (e) {
      setHata(hataMetni(e));
      setDurum('hata');
    }
  };

  const tekrar = () => {
    setHata('');
    setDurum('okuyor');
    kilit.current = false;
  };

  if (!izin) return <View style={{ flex: 1 }}><UstCubuk baslik="Kodu okut" /></View>;

  if (!izin.granted) {
    return (
      <View style={{ flex: 1 }}>
        <UstCubuk baslik="Kodu okut" />
        <View style={{ padding: 16 }}>
          <Text style={st.yazi}>Müşterinin teslim kodunu okutmak için kameraya izin verin.</Text>
          <Dugme yazi="Kameraya izin ver" onPress={izinIste} style={{ marginTop: 16 }} />
        </View>
      </View>
    );
  }

  if (durum === 'tamam') {
    return (
      <View style={{ flex: 1 }}>
        <UstCubuk baslik="Kodu okut" />
        <View style={{ padding: 16 }}>
          <View style={st.tamam}><Text style={st.tamamYazi}>✓ Kod doğrulandı, teslim kesinleşti.</Text></View>
          <Dugme yazi="Rotaya dön" onPress={() => router.dismiss(2)} style={{ marginTop: 16 }} />
        </View>
      </View>
    );
  }

  return (
    <View style={{ flex: 1, backgroundColor: '#000' }}>
      <UstCubuk baslik="Kodu okut" />
      <CameraView
        style={{ flex: 1 }}
        facing="back"
        barcodeScannerSettings={{ barcodeTypes: ['qr'] }}
        onBarcodeScanned={durum === 'okuyor' ? okundu : undefined}
      />
      <View style={[st.alt, { paddingBottom: 16 + alt }]}>
        {durum === 'gonderiyor' ? <Text style={st.yazi}>Kod doğrulanıyor…</Text> : null}
        {durum === 'okuyor' ? <Text style={st.yazi}>Müşterinin telefonundaki kodu çerçeveye getirin.</Text> : null}
        {durum === 'hata' ? (
          <>
            <Text style={[st.yazi, { color: renk.hata }]}>{hata}</Text>
            <Dugme yazi="Yeniden okut" onPress={tekrar} style={{ marginTop: 12 }} />
          </>
        ) : null}
      </View>
    </View>
  );
}

const st = StyleSheet.create({
  alt: { backgroundColor: renk.krem, padding: 16 },
  yazi: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.koyu, lineHeight: 22 },
  tamam: { backgroundColor: renk.yesilZemin, borderRadius: kose.kart, padding: 16 },
  tamamYazi: { fontFamily: yazi.govdeKalin, fontSize: 18, color: renk.bostan },
});
