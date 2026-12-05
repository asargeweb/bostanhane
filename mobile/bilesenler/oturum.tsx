// Oturum durumu React'ın kendi Context'inde. Bu büyüklükte Redux/Zustand gereksiz.

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { api, kayitMahallesiSil, oturumDusunce, tokenOku, tokenSil, tokenYaz } from '../api/istemci';
import type { KayitBilgisi, Uye } from '../api/turler';

type Oturum = {
  hazir: boolean;           // token kasadan okundu mu (okunana kadar ekran seçilmez)
  girisli: boolean;
  uye: Uye | null;
  girisYap: (telefon: string, sifre: string) => Promise<void>;
  kayitOl: (bilgi: KayitBilgisi) => Promise<void>;
  cikisYap: () => Promise<void>;
};

const OturumBaglami = createContext<Oturum | null>(null);

export function OturumSaglayici({ children }: { children: ReactNode }) {
  const [hazir, setHazir] = useState(false);
  const [girisli, setGirisli] = useState(false);
  const [uye, setUye] = useState<Uye | null>(null);

  useEffect(() => {
    tokenOku().then((t) => {
      setGirisli(!!t);
      setHazir(true);
    });
    // Sunucu 401 derse (token silinmiş, süresi geçmiş) istemci token'ı siler, biz girişe döneriz.
    oturumDusunce(() => {
      setGirisli(false);
      setUye(null);
    });
    return () => oturumDusunce(null);
  }, []);

  const girisYap = useCallback(async (telefon: string, sifre: string) => {
    const cevap = await api.giris(telefon, sifre);
    await tokenYaz(cevap.token);
    setUye(cevap.uye);
    setGirisli(true);
  }, []);

  // Kayıt da token döndürüyor: üye ayrıca giriş yapmadan doğrudan vitrine geçer.
  const kayitOl = useCallback(async (bilgi: KayitBilgisi) => {
    const cevap = await api.kayit(bilgi);
    await tokenYaz(cevap.token);
    setUye(cevap.uye);
    setGirisli(true);
  }, []);

  const cikisYap = useCallback(async () => {
    try {
      await api.cikis();
    } catch {
      // Sunucuya ulaşılamasa da telefondaki oturum kapanmalı.
    }
    await tokenSil();
    await kayitMahallesiSil().catch(() => {});
    setUye(null);
    setGirisli(false);
  }, []);

  const deger = useMemo(() => ({ hazir, girisli, uye, girisYap, kayitOl, cikisYap }),
    [hazir, girisli, uye, girisYap, kayitOl, cikisYap]);
  return <OturumBaglami.Provider value={deger}>{children}</OturumBaglami.Provider>;
}

export function useOturum(): Oturum {
  const o = useContext(OturumBaglami);
  if (!o) throw new Error('useOturum, OturumSaglayici içinde kullanılmalı');
  return o;
}
