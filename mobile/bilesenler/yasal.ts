// Yasal metinler uygulamanın İÇİNDE açılır (expo-web-browser: Android'de Custom Tab, iOS'ta
// SFSafariViewController). Kapatınca müşteri bulunduğu ekrana döner; oturum kaybolmaz.
// Uygulamada Linking.openURL ile site açılmaz (CLAUDE.md kuralı); tek kaynak sitedeki metin.

import * as WebBrowser from 'expo-web-browser';
import { SITE } from '../api/istemci';
import { renk } from '../tema';

export const YASAL = {
  aydinlatma: { yol: 'aydinlatma-metni/', ad: 'Aydınlatma metni' },
  kullanim: { yol: 'kullanim-kosullari/', ad: 'Kullanım koşulları' },
  gizlilik: { yol: 'gizlilik-politikasi/', ad: 'Gizlilik politikası' },
  onBilgi: { yol: 'on-bilgilendirme-formu/', ad: 'Ön bilgilendirme formu' },
  mesafeli: { yol: 'mesafeli-satis-sozlesmesi/', ad: 'Mesafeli satış sözleşmesi' },
  iade: { yol: 'iptal-ve-iade/', ad: 'İptal ve iade' },
} as const;

export function yasalAc(ad: keyof typeof YASAL) {
  return WebBrowser.openBrowserAsync(SITE + YASAL[ad].yol, {
    toolbarColor: renk.krem,
    controlsColor: renk.bostan,
    presentationStyle: WebBrowser.WebBrowserPresentationStyle.PAGE_SHEET,
    showTitle: true,
    enableBarCollapsing: true,
  });
}
