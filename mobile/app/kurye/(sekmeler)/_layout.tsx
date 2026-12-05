// Kuryenin alt menüsü; müşterinin Tezgâh/Sepet menüsüyle karışmaz.
import { Tabs } from 'expo-router';
import { Kisi, Liste } from '../../../bilesenler/ikonlar';
import { renk, yazi } from '../../../tema';

export default function KuryeSekmeleri() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: renk.bostan,
        tabBarInactiveTintColor: renk.acikGri,
        tabBarStyle: { backgroundColor: renk.beyaz, borderTopColor: renk.cizgi, minHeight: 60 },
        tabBarLabelStyle: { fontFamily: yazi.govdeKalin, fontSize: 12 },
        sceneStyle: { backgroundColor: renk.krem },
      }}
    >
      <Tabs.Screen name="index" options={{ title: 'Bugün', tabBarIcon: ({ color }) => <Liste renk={String(color)} /> }} />
      <Tabs.Screen name="hesap" options={{ title: 'Hesap', tabBarIcon: ({ color }) => <Kisi renk={String(color)} /> }} />
    </Tabs>
  );
}
