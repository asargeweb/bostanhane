// Kurye yığını: kendi alt menüsü (Bugün · Hesap) ve rota / teslim / kod okutma ekranları.
import { Stack } from 'expo-router';
import { renk } from '../../tema';

export default function KuryeYigini() {
  return <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: renk.krem } }} />;
}
