// Play yükleme anahtarıyla release imzası (talimat 05.12-6).
// android/ klasörü her `expo prebuild`'de yeniden üretiliyor; elle yazılan imza ayarı ve
// android/keystore.properties orada kayboluyor. Bu eklenti ayarı her prebuild'de yeniden yazar.
// Şifreler git'te değil: C:\ASARGE\bostanhane\anahtar\keystore.properties (android/'in üç üstü).
// Dosya yoksa debug derlemesi etkilenmez; release derlemesi durur (debug imzalı paket
// mağazaya gitmesin).
const { withAppBuildGradle } = require('expo/config-plugins');

const ISARET = '// bostanhane-imza';
const OKU = `    ${ISARET}
    def anahtarDosyasi = rootProject.file("../../../anahtar/keystore.properties")
    def anahtar = new Properties()
    if (anahtarDosyasi.exists()) { anahtarDosyasi.withInputStream { anahtar.load(it) } }
    signingConfigs {
        if (anahtarDosyasi.exists()) {
            release {
                storeFile file(anahtar["storeFile"])
                storePassword anahtar["storePassword"]
                keyAlias anahtar["keyAlias"]
                keyPassword anahtar["keyPassword"]
            }
        }
        debug {`;
const DENETIM = `
${ISARET}: release istenip anahtar yoksa dur (debug derlemesi etkilenmez).
gradle.taskGraph.whenReady { graf ->
    if (!rootProject.file("../../../anahtar/keystore.properties").exists() &&
            graf.allTasks.any { it.name.toLowerCase().contains("release") && it.project == project }) {
        throw new GradleException("anahtar/keystore.properties yok: release imzalanamaz.")
    }
}
`;

module.exports = function imza(config) {
  return withAppBuildGradle(config, (c) => {
    let s = c.modResults.contents;
    if (s.includes(ISARET)) return c;
    const once = s;
    s = s.replace(/    signingConfigs \{\n        debug \{/, OKU);
    s = s.replace(
      // buildTypes içindeki release: signingConfigs'teki release bloğuyla karışmasın.
      /(buildTypes \{[\s\S]*?\n        release \{[\s\S]*?)signingConfig signingConfigs\.debug/,
      '$1signingConfig anahtarDosyasi.exists() ? signingConfigs.release : null');
    if (s === once || !s.includes('signingConfigs.release : null')) {
      throw new Error('imza eklentisi: build.gradle beklenen biçimde değil, imza ayarı yazılamadı.');
    }
    c.modResults.contents = s + DENETIM;
    return c;
  });
};
