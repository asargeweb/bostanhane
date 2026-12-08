/* Bostanhane bildirim service worker'ı (ORTAK-ALTYAPI 09.12, İş 1).
   Yalnız push gösterir ve tıklanınca sayfayı açar. fetch dinlemiyor, önbellek yok. */
self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (e) { e.waitUntil(self.clients.claim()); });

self.addEventListener("push", function (e) {
  var v = {};
  try { v = e.data ? e.data.json() : {}; } catch (h) { v = {}; }
  e.waitUntil(self.registration.showNotification(v.baslik || "Bostanhane", {
    body: v.metin || "",
    icon: "/static/panel/simge-192.png",
    badge: "/static/panel/simge-192.png",
    data: { url: v.url || "/" }
  }));
});

self.addEventListener("notificationclick", function (e) {
  e.notification.close();
  var hedef = new URL((e.notification.data && e.notification.data.url) || "/", self.location.origin);
  if (hedef.origin !== self.location.origin) hedef = new URL("/", self.location.origin);
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(function (pencereler) {
    for (var i = 0; i < pencereler.length; i++) {
      if (pencereler[i].url === hedef.href && "focus" in pencereler[i]) return pencereler[i].focus();
    }
    return self.clients.openWindow(hedef.href);
  }));
});
