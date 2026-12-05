import { Fraunces_600SemiBold } from '@expo-google-fonts/fraunces';
import { Karla_400Regular, Karla_700Bold } from '@expo-google-fonts/karla';
import { useFonts } from 'expo-font';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { OturumSaglayici, useOturum } from '../bilesenler/oturum';
import { renk } from '../tema';

function Yigin() {
  const { hazir, girisli } = useOturum();
  // Token kasadan okunana kadar ekran seçilmez: girişli kişi bir an giriş ekranını görmesin.
  if (!hazir) return null;
  return (
    <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: renk.krem } }}>
      {/* Girişsiz kişi yalnızca giriş ekranını, girişli kişi geri kalanı görür. */}
      <Stack.Protected guard={!girisli}>
        <Stack.Screen name="giris" />
        <Stack.Screen name="kayit" />
      </Stack.Protected>
      {/* "Mahallemize gelin" hem girişsiz hem girişli açılır. */}
      <Stack.Screen name="mahallem" />
      <Stack.Protected guard={girisli}>
        <Stack.Screen name="(sekmeler)" />
        <Stack.Screen name="urun/[slug]" />
        <Stack.Screen name="siparis/[numara]" />
        <Stack.Screen name="adresler" />
        <Stack.Screen name="adres" />
        <Stack.Screen name="sifre" />
        <Stack.Screen name="kurye/index" />
      </Stack.Protected>
    </Stack>
  );
}

export default function KokDuzen() {
  const [yuklendi] = useFonts({ Fraunces_600SemiBold, Karla_400Regular, Karla_700Bold });
  if (!yuklendi) return null;
  return (
    <OturumSaglayici>
      <StatusBar style="dark" />
      <Yigin />
    </OturumSaglayici>
  );
}
