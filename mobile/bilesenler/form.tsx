// Girdili her ekranın ortak iskeleti ve kutusu. Klavye davranışı tek yerde.
//
// Neden kendi hesabımız (talimat 05.12-5 A): Android 15'te uygulama kenardan kenara (edge-to-edge)
// çiziliyor; o modda pencere klavye için küçülmüyor, `adjustResize` ve KeyboardAvoidingView
// hiçbir şey yapmıyor. Öykünücüde (Android 15) görüldü: kutu klavyenin altında kalıyordu.
// Klavyenin üst kenarını RN'in kendi `keyboardDidShow` olayından okuyup:
//   1. kaydırma alanının altına klavye kadar boşluk ekliyoruz (en alttaki kutu da yukarı çıkabilsin),
//   2. odaklı kutuyu klavyenin ALT_PAY px üstüne kaydırıyoruz,
//   3. klavye kapanınca boşluk kalkıyor, ekran eski yerine dönüyor.
// iOS'ta `automaticallyAdjustKeyboardInsets` aynı işi kendisi yapıyor; orada bu hesap çalışmaz.
// `keyboardShouldPersistTaps="handled"`: klavye açıkken düğmeye ilk dokunuşta basılır;
// boş alana dokununca klavye kapanır.

import { createContext, forwardRef, useCallback, useContext, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { Dimensions, Keyboard, Platform, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import type { ScrollViewInstance, ScrollViewProps, TextInputInstance, TextInputProps } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { kose, renk, yazi } from '../tema';

const ALT_PAY = 28;
const ANDROID = Platform.OS === 'android';

// Girdi odaklanınca (klavye zaten açıkken kutudan kutuya geçişte) iskelete haber verir.
const OdakBildir = createContext<() => void>(() => {});

/**
 * Klavye açıkken odaklı kutuyu görünür tutan kaydırma alanı (yalnız Android'de hesap yapar).
 * Girdi'yi kullanmayan ekranlar da `useKlavyeKaydirma()` ile aynı davranışı alabilir.
 */
export function useKlavyeKaydirma() {
  const kaydirma = useRef<ScrollViewInstance>(null);
  const konum = useRef(0);
  const klavyeUstu = useRef<number | null>(null);
  const [bosluk, setBosluk] = useState(0);

  const odakliyiGoster = useCallback(() => {
    if (!ANDROID || klavyeUstu.current == null) return;
    const kutu = TextInput.State.currentlyFocusedInput() as unknown as TextInputInstance | null;
    if (!kutu || !kaydirma.current) return;
    // Boşluk eklendikten sonraki çizimi bekle; yoksa kaydırma alanı henüz yeterince uzun değil.
    requestAnimationFrame(() => {
      kutu.measureInWindow((_x, y, _g, h) => {
        const sinir = (klavyeUstu.current ?? 0) - ALT_PAY;
        const tasan = y + h - sinir;
        if (tasan > 0) kaydirma.current?.scrollTo({ y: konum.current + tasan, animated: true });
        else if (y < 80) kaydirma.current?.scrollTo({ y: Math.max(0, konum.current + y - 96), animated: true });
      });
    });
  }, []);

  useEffect(() => {
    if (!ANDROID) return;
    const ac = Keyboard.addListener('keyboardDidShow', (e) => {
      const ekran = Dimensions.get('screen').height;
      // screenY klavyenin üst kenarı (ekran koordinatı, kenardan kenara çizimde pencereyle aynı).
      klavyeUstu.current = e.endCoordinates.screenY || ekran - e.endCoordinates.height;
      setBosluk(ekran - klavyeUstu.current);
      setTimeout(odakliyiGoster, 30);
    });
    const kapa = Keyboard.addListener('keyboardDidHide', () => {
      klavyeUstu.current = null;
      setBosluk(0);
    });
    return () => { ac.remove(); kapa.remove(); };
  }, [odakliyiGoster]);

  return {
    bosluk,
    odakliyiGoster,
    ozellikler: {
      ref: kaydirma,
      keyboardShouldPersistTaps: 'handled' as const,
      keyboardDismissMode: 'none' as const, // kaydırınca kapanmasın: Kaydet'e klavye açıkken ulaşılsın
      automaticallyAdjustKeyboardInsets: true,
      scrollEventThrottle: 16,
      onScroll: (e: { nativeEvent: { contentOffset: { y: number } } }) => { konum.current = e.nativeEvent.contentOffset.y; },
    },
  };
}

export function FormKaydirma({ children, padding = 16, ...kalan }: ScrollViewProps & { children: ReactNode; padding?: number }) {
  const alt = useSafeAreaInsets().bottom;
  const k = useKlavyeKaydirma();
  return (
    <OdakBildir.Provider value={k.odakliyiGoster}>
      <ScrollView
        style={{ flex: 1 }}
        {...k.ozellikler}
        {...kalan}
        contentContainerStyle={[{ padding, paddingBottom: 32 + Math.max(alt, k.bosluk) }, kalan.contentContainerStyle]}
      >
        {children}
      </ScrollView>
    </OdakBildir.Provider>
  );
}

type GirdiOzellik = TextInputProps & { etiket?: string; hata?: string[]; onek?: string; ipucu?: string };

/** Etiketli kutu. `onSubmitEditing` ile sıradaki kutuya geçilir; son kutuda returnKeyType="done". */
export const Girdi = forwardRef<TextInputInstance, GirdiOzellik>(function Girdi(
  { etiket, hata, onek, ipucu, style, onFocus, ...kalan }, ref,
) {
  const odakBildir = useContext(OdakBildir);
  const kutu = (
    <TextInput
      ref={ref}
      placeholderTextColor={renk.acikGri}
      returnKeyType={kalan.returnKeyType ?? 'next'}
      submitBehavior={kalan.returnKeyType === 'done' ? 'blurAndSubmit' : 'submit'}
      {...kalan}
      onFocus={(e) => { onFocus?.(e); odakBildir(); }}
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
