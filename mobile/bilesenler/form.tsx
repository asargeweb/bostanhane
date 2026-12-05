// Girdili her ekranın ortak iskeleti ve kutusu. Klavye davranışı tek yerde (talimat 05.12-4 §1):
// - Android'de app.json `softwareKeyboardLayoutMode: "resize"`: ekran küçülür, kaydırma doğal çalışır.
// - iOS'ta `automaticallyAdjustKeyboardInsets`: kaydırma alanı klavye kadar uzar.
// - `keyboardShouldPersistTaps="handled"`: klavye açıkken düğmeye ilk dokunuşta basılır;
//   boş alana dokununca klavye kapanır.
// - Odaklanan kutu görünür alana kaydırılır, altında en az 16px kalır (ALT_PAY).

import { forwardRef, useRef } from 'react';
import type { ReactNode } from 'react';
import { KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import type { ScrollViewProps, TextInputInstance, TextInputProps } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { kose, renk, yazi } from '../tema';

const ALT_PAY = 24;

export function FormKaydirma({ children, padding = 16, ...kalan }: ScrollViewProps & { children: ReactNode; padding?: number }) {
  const alt = useSafeAreaInsets().bottom;
  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="on-drag"
        automaticallyAdjustKeyboardInsets
        {...kalan}
        contentContainerStyle={[{ padding, paddingBottom: 32 + alt }, kalan.contentContainerStyle]}
      >
        {children}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

type GirdiOzellik = TextInputProps & { etiket?: string; hata?: string[]; onek?: string; ipucu?: string };

/** Etiketli kutu. `onSubmitEditing` ile sıradaki kutuya geçilir; son kutuda returnKeyType="done". */
export const Girdi = forwardRef<TextInputInstance, GirdiOzellik>(function Girdi(
  { etiket, hata, onek, ipucu, style, ...kalan }, ref,
) {
  const kutu = (
    <TextInput
      ref={ref}
      placeholderTextColor={renk.acikGri}
      returnKeyType={kalan.returnKeyType ?? 'next'}
      submitBehavior={kalan.returnKeyType === 'done' ? 'blurAndSubmit' : 'submit'}
      {...kalan}
      style={onek ? [st.ici, style] : [st.girdi, style]}
    />
  );
  return (
    <View>
      {etiket ? <Text style={st.etiket}>{etiket}</Text> : null}
      {onek ? (
        <View style={[st.girdi, { flexDirection: 'row', alignItems: 'center' }]}>
          <Text style={st.onek}>{onek}</Text>
          {kutu}
        </View>
      ) : kutu}
      {ipucu ? <Text style={st.ipucu}>{ipucu}</Text> : null}
      {hata?.length ? <Text style={st.alanHata}>{hata.join(' ')}</Text> : null}
    </View>
  );
});

/** Sıradaki kutuya geçiş için ref dizisi: `const r = useSiradakiler(5)`, `r.sonraki(0)`. */
export function useSiradakiler(adet: number) {
  const refler = useRef<(TextInputInstance | null)[]>(Array(adet).fill(null));
  return {
    ref: (i: number) => (el: TextInputInstance | null) => { refler.current[i] = el; },
    sonraki: (i: number) => () => refler.current[i + 1]?.focus(),
  };
}

export const st = StyleSheet.create({
  etiket: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.koyu, marginTop: 12, marginBottom: 6 },
  girdi: {
    minHeight: 52, backgroundColor: renk.beyaz, borderWidth: 1, borderColor: renk.cizgi, borderRadius: kose.kart,
    paddingHorizontal: 14, fontFamily: yazi.govde, fontSize: 16, color: renk.koyu,
  },
  ici: { flex: 1, minHeight: 50, fontFamily: yazi.govde, fontSize: 16, color: renk.koyu },
  onek: { fontFamily: yazi.govdeKalin, fontSize: 16, color: renk.gri, marginRight: 8 },
  ipucu: { fontFamily: yazi.govde, fontSize: 13, color: renk.gri, marginTop: 4 },
  alanHata: { fontFamily: yazi.govdeKalin, fontSize: 13, color: renk.hata, marginTop: 4 },
  hata: { fontFamily: yazi.govdeKalin, fontSize: 14, color: renk.hata, marginTop: 12, lineHeight: 20 },
});

export { ALT_PAY };
