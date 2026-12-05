// Sokak · bina no · kat · daire · adres adı · kuryeye not. Kayıt (adım 3) ve adres formu aynısını kullanır.
// İleri tuşu sıradaki kutuya geçer; bina/kat/daire sayı klavyesi açar; son kutuda klavye kapanır.

import { Text, View } from 'react-native';
import { Girdi, st, useSiradakiler } from './form';

export type AdresBilgisi = {
  acik_adres: string; bina_no: string; kat: string; daire: string; baslik: string; tarif: string;
};

export const BOS_ADRES: AdresBilgisi = { acik_adres: '', bina_no: '', kat: '', daire: '', baslik: 'Ev', tarif: '' };

export function adresTamam(a: AdresBilgisi) {
  return a.acik_adres.trim().length > 0 && a.baslik.trim().length > 0;
}

export default function AdresAlanlari({ adres, degisti, hatalar = {} }: {
  adres: AdresBilgisi; degisti: (a: AdresBilgisi) => void; hatalar?: Record<string, string[]>;
}) {
  const s = useSiradakiler(6);
  const yaz = (alan: keyof AdresBilgisi, sinir: number) => (t: string) => degisti({ ...adres, [alan]: t.slice(0, sinir) });
  return (
    <View>
      <Girdi ref={s.ref(0)} etiket="Sokak, cadde, apartman" value={adres.acik_adres} onChangeText={yaz('acik_adres', 300)}
        placeholder="Örnek: Atatürk Cd. Gül Apt." onSubmitEditing={s.sonraki(0)} autoCapitalize="words"
        hata={hatalar.acik_adres} />
      <View style={{ flexDirection: 'row', gap: 10 }}>
        <View style={{ flex: 1 }}>
          <Girdi ref={s.ref(1)} etiket="Bina no" value={adres.bina_no} onChangeText={yaz('bina_no', 10)}
            keyboardType="number-pad" onSubmitEditing={s.sonraki(1)} />
        </View>
        <View style={{ flex: 1 }}>
          <Girdi ref={s.ref(2)} etiket="Kat" value={adres.kat} onChangeText={yaz('kat', 10)}
            keyboardType="number-pad" onSubmitEditing={s.sonraki(2)} />
        </View>
        <View style={{ flex: 1 }}>
          <Girdi ref={s.ref(3)} etiket="Daire" value={adres.daire} onChangeText={yaz('daire', 10)}
            keyboardType="number-pad" onSubmitEditing={s.sonraki(3)} />
        </View>
      </View>
      {[...(hatalar.bina_no ?? []), ...(hatalar.kat ?? []), ...(hatalar.daire ?? [])].map((h) => (
        <Text key={h} style={st.alanHata}>{h}</Text>
      ))}
      <Girdi ref={s.ref(4)} etiket="Adres adı" value={adres.baslik} onChangeText={yaz('baslik', 40)}
        placeholder="Ev, İş, Annem" onSubmitEditing={s.sonraki(4)} hata={hatalar.baslik} />
      <Girdi ref={s.ref(5)} etiket="Kapıda bulunamazsanız not (isteğe bağlı)" value={adres.tarif}
        onChangeText={yaz('tarif', 200)} placeholder="Zil çalışmıyor, arayın." returnKeyType="done"
        hata={hatalar.tarif} />
    </View>
  );
}
