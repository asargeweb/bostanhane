// Oturum durumu React'ın kendi Context'inde. Bu büyüklükte Redux/Zustand gereksiz.

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import {
  api, kayitMahallesiSil, oturumDusunce, rolOku, rolSil, rolYaz, tokenOku, tokenSil, tokenYaz,
} from '../api/istemci';
import type { KayitBilgisi, Uye } from '../api/turler';

type Oturum = {
  hazir: boolean;           // token kasadan okundu mu (okunana kadar ekran seçilmez)
  girisli: boolean;
  uye: Uye | null;
  kurye: boolean;           // rol kurye: müşteri sekmeleri yerine kurye yığını açılır
  girisYap: (telefon: string, sifre: string) => Promise<void>;
  // `sonra`: token yazıldıktan sonra, ekran vitrine geçmeden önce (kayıtta adresi açmak için).
  kayitOl: (bilgi: KayitBilgisi, sonra?: () => Promise<void>) => Promise<void>;
  cikisYap: () => Promise<void>;
};

const OturumBaglami = createContext<Oturum | null>(null);

export function OturumSaglayici({ children }: { children: ReactNode }) {
  const [hazir, setHazir] = useState(false);
  const [girisli, setGirisli] = useState(false);
  const [uye, setUye] = useState<Uye | null>(null);
  const [rol, setRol] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([tokenOku(), rolOku()]).then(([t, r]) => {
      setRol(r);
      setGirisli(!!t);
      setHazir(true);
      // Rol panelden değişmiş olabilir; ağ varsa sessizce tazelenir.
      if (t) {
        api.ben().then((u) => { setUye(u); setRol(u.rol); rolYaz(u.rol).catch(() => {}); }).catch(() => {});
      }
    });
    // Sunucu 401 derse (token silinmiş, süresi geçmiş) istemci token'ı siler, biz girişe döneriz.
    oturumDusunce(() => {
      setGirisli(false);
      setUye(null);
      setRol(null);
    });
    return () => oturumDusunce(null);
  }, []);

  const girisYap = useCallback(async (telefon: string, sifre: string) => {
    const cevap = await api.giris(telefon, sifre);
    await tokenYaz(cevap.token);
    await rolYaz(cevap.uye.rol);
    setRol(cevap.uye.rol);
    setUye(cevap.uye);
    setGirisli(true);
  }, []);

  // Kayıt da token döndürüyor: üye ayrıca giriş yapmadan doğrudan vitrine geçer.
  const kayitOl = useCallback(async (bilgi: KayitBilgisi, sonra?: () => Promise<void>) => {
    const cevap = await api.kayit(bilgi);
    await tokenYaz(cevap.token);
    await rolYaz(cevap.uye.rol);
    // Üyelik açıldı; bundan sonraki adım (adres) başarısız olsa da oturum açılır.
    await sonra?.().catch(() => {});
    setRol(cevap.uye.rol);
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
    await rolSil().catch(() => {});
    setRol(null);
    setUye(null);
    setGirisli(false);
  }, []);

  const kurye = rol === 'kurye';
  const deger = useMemo(() => ({ hazir, girisli, uye, kurye, girisYap, kayitOl, cikisYap }),
    [hazir, girisli, uye, kurye, girisYap, kayitOl, cikisYap]);
  return <OturumBaglami.Provider value={deger}>{children}</OturumBaglami.Provider>;
}

export function useOturum(): Oturum {
  const o = useContext(OturumBaglami);
  if (!o) throw new Error('useOturum, OturumSaglayici içinde kullanılmalı');
  return o;
}
