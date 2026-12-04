import { Tabs } from 'expo-router';
import { Kisi, Liste, SepetIkon, Tezgah } from '../../bilesenler/ikonlar';
import { renk, yazi } from '../../tema';

export default function SekmeDuzeni() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: renk.bostan,
        tabBarInactiveTintColor: renk.acikGri,
        tabBarStyle: { backgroundColor: renk.beyaz, borderTopColor: renk.cizgi, minHeight: 60 },
        tabBarLabelStyle: { fontFamily: yazi.govdeKalin, fontSize: 11 },
        sceneStyle: { backgroundColor: renk.krem },
      }}
    >
      <Tabs.Screen name="index" options={{ title: 'Tezgâh', tabBarIcon: ({ color }) => <Tezgah renk={String(color)} /> }} />
      <Tabs.Screen name="sepet" options={{ title: 'Sepet', tabBarIcon: ({ color }) => <SepetIkon renk={String(color)} /> }} />
      <Tabs.Screen name="siparisler" options={{ title: 'Siparişlerim', tabBarIcon: ({ color }) => <Liste renk={String(color)} /> }} />
      <Tabs.Screen name="hesabim" options={{ title: 'Hesabım', tabBarIcon: ({ color }) => <Kisi renk={String(color)} /> }} />
    </Tabs>
  );
}
