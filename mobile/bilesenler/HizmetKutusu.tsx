// "Kuryemiz mahallenize geliyor mu" kutusu. Üye ol ekranı ile adres formu aynı kutuyu gösterir.

import { Pressable, StyleSheet, Text, View } from 'react-native';
import type { HizmetAlani } from '../api/turler';
import { DOKUNMA, kose, renk, yazi } from '../tema';

export default function HizmetKutusu({ bilgi, mahalleTalebi, kargoCumlesi = 'üye olup devam edebilirsiniz' }: {
  bilgi: HizmetAlani; mahalleTalebi: () => void; kargoCumlesi?: string;
}) {
  if (bilgi.yerel_teslimat) {
    return (
      <View style={[st.bilgi, { backgroundColor: renk.yesilZemin }]}>
        <Text style={[st.bilgiBaslik, { color: renk.bostan }]}>{bilgi.mahalle.ad} mahallesine kuryemiz geliyor.</Text>
        {bilgi.teslim_gunleri ? <Text style={st.bilgiYazi}>Teslim günleri: {bilgi.teslim_gunleri}</Text> : null}
      </View>
    );
  }
  return (
    <View style={[st.bilgi, { backgroundColor: renk.sariZemin }]}>
      <Text style={[st.bilgiBaslik, { color: renk.harman }]}>{bilgi.mahalle.ad} mahallesine kuryemiz henüz gitmiyor.</Text>
      <Text style={st.bilgiYazi}>
        Dayanıklı ürünleri kargo ile gönderiyoruz; {kargoCumlesi}.
        {bilgi.kargo?.not ? ` ${bilgi.kargo.not}` : ''}
      </Text>
      <Pressable style={st.bag} onPress={mahalleTalebi}>
        <Text style={st.bagYazi}>Mahallenize gelmemizi isteyin</Text>
      </Pressable>
    </View>
  );
}

const st = StyleSheet.create({
  bilgi: { marginTop: 12, padding: 14, borderRadius: kose.kart },
  bilgiBaslik: { fontFamily: yazi.govdeKalin, fontSize: 15 },
  bilgiYazi: { fontFamily: yazi.govde, fontSize: 14, color: renk.koyu, marginTop: 4, lineHeight: 20 },
  bag: { minHeight: DOKUNMA, justifyContent: 'center' },
  bagYazi: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.bostan, textDecorationLine: 'underline' },
});
