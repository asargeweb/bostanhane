{% load static %}/* Bostanhane Yönetim — service worker (talimat 06.12 §1).
   Yalnız uygulama kabuğu önbelleğe girer: CSS, JS, simge, yazı tipi.
   Veri (sayfalar, sipariş listesi) ASLA önbelleğe alınmaz: bayat sipariş
   listesi tehlikelidir, yöneticinin gördüğü sayı her zaman canlı olmalı.
   Bağlantı yoksa sayfa yerine "Bağlantı yok — yeniden dene" kutusu gelir. */
const SURUM = "panel-kabuk-2";   // kabuk değişince artır: eski önbellek silinir
const CEVRIMDISI = "{% url 'panel_cevrimdisi' %}";
const KABUK = [CEVRIMDISI, "{% static 'panel/panel.css' %}", "{% static 'panel/panel.js' %}",
               "{% static 'panel/simge-192.png' %}"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(SURUM).then((c) => c.addAll(KABUK)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys()
    .then((adlar) => Promise.all(adlar.filter((a) => a !== SURUM).map((a) => caches.delete(a))))
    .then(() => self.clients.claim()));
});

function kabukMu(url) {
  if (url.origin === self.location.origin) return url.pathname.startsWith("/static/");
  return url.hostname === "fonts.googleapis.com" || url.hostname === "fonts.gstatic.com";
}

self.addEventListener("fetch", (e) => {
  const istek = e.request;
  if (istek.method !== "GET") return;               // form gönderimi hep ağdan
  const url = new URL(istek.url);

  if (istek.mode === "navigate") {
    // Sayfa: yalnız ağdan. Ağ yoksa çevrimdışı kutusu; eski veri gösterilmez.
    e.respondWith(fetch(istek).catch(() => caches.match(CEVRIMDISI)));
    return;
  }
  if (!kabukMu(url)) return;                         // veri ve medya: tarayıcıya bırak
  e.respondWith(caches.match(istek).then((var_olan) => var_olan || fetch(istek).then((yanit) => {
    if (yanit.ok || yanit.type === "opaque") {
      const kopya = yanit.clone();
      caches.open(SURUM).then((c) => c.put(istek, kopya));
    }
    return yanit;
  })));
});
