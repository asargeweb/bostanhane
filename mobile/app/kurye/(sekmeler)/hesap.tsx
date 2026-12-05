// Kurye · Hesap: kim girişli, çıkış.
import { useState } from 'react';
import { Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { st } from '../../../bilesenler/kurye';
import { Dugme } from '../../../bilesenler/ortak';
import { useOturum } from '../../../bilesenler/oturum';
import { telefonYaz } from '../../../yardimci';

export default function KuryeHesapEkrani() {
  const ust = useSafeAreaInsets().top;
  const { uye, cikisYap } = useOturum();
  const [cikiyor, setCikiyor] = useState(false);
  return (
    <View style={{ flex: 1, paddingTop: ust + 8, paddingHorizontal: 14, paddingBottom: 24 }}>
      <Text style={st.baslik}>Hesap</Text>
      {uye ? (
        <View style={[st.kart, { flexDirection: 'column', alignItems: 'flex-start', marginTop: 12 }]}>
          <Text style={st.ad}>{uye.ad_soyad}</Text>
          <Text style={st.alt}>{telefonYaz(uye.telefon)} · Kurye</Text>
        </View>
      ) : null}
      <View style={{ flex: 1 }} />
      <Dugme yazi="Çıkış yap" tur="tehlike" bekliyor={cikiyor}
        onPress={async () => { setCikiyor(true); await cikisYap(); }} />
    </View>
  );
}
