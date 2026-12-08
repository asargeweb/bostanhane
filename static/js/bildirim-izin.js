/* "Bildirim al" düğmesi (ORTAK-ALTYAPI 09.12, İş 1).
   İzin yalnız kullanıcı düğmeye basınca istenir. Tarayıcı desteklemiyorsa kutu hiç görünmez. */
(function () {
  "use strict";
  var kutu = document.querySelector("[data-push]");
  if (!kutu || !("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) return;
  var ac = kutu.querySelector("[data-push-ac]");
  var kapat = kutu.querySelector("[data-push-kapat]");
  var metin = kutu.querySelector(".push-metin");

  function anahtarCevir(b64) {
    var dolgu = "=".repeat((4 - b64.length % 4) % 4);
    var ham = atob((b64 + dolgu).replace(/-/g, "+").replace(/_/g, "/"));
    var dizi = new Uint8Array(ham.length);
    for (var i = 0; i < ham.length; i++) dizi[i] = ham.charCodeAt(i);
    return dizi;
  }
  function yolla(adres, abonelik) {
    return fetch(adres, { method: "POST", credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": kutu.dataset.csrf },
      body: JSON.stringify(abonelik) });
  }
  function durum(acik) {
    ac.hidden = acik; kapat.hidden = !acik;
    if (acik) metin.textContent = "Bu tarayıcıda bildirim açık.";
  }

  navigator.serviceWorker.register("/push-sw.js", { scope: "/" }).then(function (kayit) {
    if (Notification.permission === "denied") {
      metin.textContent = "Bildirimler tarayıcı ayarlarından kapalı.";
      ac.hidden = true; kutu.hidden = false; return;
    }
    return kayit.pushManager.getSubscription().then(function (var_olan) {
      durum(!!var_olan); kutu.hidden = false;

      ac.addEventListener("click", function () {
        ac.disabled = true;
        Notification.requestPermission().then(function (izin) {
          if (izin !== "granted") { metin.textContent = "İzin verilmedi."; return; }
          return kayit.pushManager.subscribe({ userVisibleOnly: true,
            applicationServerKey: anahtarCevir(kutu.dataset.anahtar) })
            .then(function (a) { return yolla(kutu.dataset.abone, a.toJSON()); })
            .then(function (y) { if (y.ok) durum(true); else metin.textContent = "Kaydedilemedi."; });
        }).catch(function () { metin.textContent = "Kaydedilemedi."; })
          .finally(function () { ac.disabled = false; });
      });

      kapat.addEventListener("click", function () {
        kayit.pushManager.getSubscription().then(function (a) {
          if (!a) { durum(false); return; }
          return yolla(kutu.dataset.birak, { endpoint: a.endpoint })
            .then(function () { return a.unsubscribe(); })
            .then(function () { durum(false); metin.textContent = "Bildirim kapatıldı."; });
        });
      });
    });
  }).catch(function () { /* SW kaydedilemedi: kutu gizli kalır */ });
})();
