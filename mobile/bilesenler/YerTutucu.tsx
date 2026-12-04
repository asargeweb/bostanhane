// Henüz yazılmamış ekranlar için. Talimat: bu gece yalnızca Giriş ve Vitrin çalışır.

import { Text, View } from 'react-native';
import { renk, yazi } from '../tema';

export default function YerTutucu({ ad }: { ad: string }) {
  return (
    <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: renk.krem, padding: 24 }}>
      <Text style={{ fontFamily: yazi.baslik, fontSize: 22, color: renk.koyu }}>{ad}</Text>
      <Text style={{ fontFamily: yazi.govde, fontSize: 15, color: renk.gri, marginTop: 8 }}>Bu ekran yakında.</Text>
    </View>
  );
}
