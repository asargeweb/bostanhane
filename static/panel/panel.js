/* Bostanhane Yönetim — telefon paneli. Talimat 06.12.
   Sayfalar sunucuda çiziliyor; burada yalnız: service worker kaydı, kesim geri
   sayımı, yüklenirken iskelet, ürün kartında yerinde kaydetme, klavye kuralı. */
(function () {
  "use strict";

  // -- PWA: service worker /panel/ kapsamında
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/panel/sw.js", { scope: "/panel/" }).catch(function () {});
  }

  // -- kısa onay
  var toast = document.getElementById("toast");
  var toastZamani;
  function goster(metin, hata) {
    if (!toast) return;
    toast.textContent = metin;
    toast.classList.toggle("hata", !!hata);
    toast.classList.add("gorunur");
    clearTimeout(toastZamani);
    toastZamani = setTimeout(function () { toast.classList.remove("gorunur"); }, 2600);
  }

  // -- kesim geri sayımı: kalan süre sunucudan geliyor; telefonun saatine
  // bakılmıyor, yalnız sayfa açıldığından beri geçen süre düşülüyor.
  var serit = document.querySelector(".kesim-serit[data-kalan]");
  if (serit) {
    var kalan = parseInt(serit.getAttribute("data-kalan"), 10);
    var baslangic = performance.now();
    var sayac = serit.querySelector(".sayac");
    var iki = function (n) { return (n < 10 ? "0" : "") + n; };
    var ciz = function () {
      var s = Math.max(0, Math.round(kalan - (performance.now() - baslangic) / 1000));
      if (s === 0) { sayac.textContent = "kesildi"; return; }
      var g = Math.floor(s / 86400), sa = Math.floor(s % 86400 / 3600), dk = Math.floor(s % 3600 / 60);
      sayac.textContent = g > 0 ? g + " g " + sa + " sa" : iki(sa) + ":" + iki(dk) + ":" + iki(s % 60);
    };
    ciz();
    setInterval(ciz, 1000);
  }

  // -- yüklenirken iskelet: sayfa değişirken boş ekran yerine
  var icerik = document.getElementById("icerik");
  var iskelet = document.getElementById("iskelet");
  function iskeletGoster() {
    if (icerik && iskelet) { icerik.innerHTML = ""; icerik.appendChild(iskelet.content.cloneNode(true)); }
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest("a[href]");
    if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || a.target) return;
    var url = new URL(a.href, location.href);
    if (url.origin !== location.origin || !url.pathname.startsWith("/panel/") || url.hash) return;
    if (url.pathname === location.pathname && url.search === location.search) return;
    iskeletGoster();
  });
  // Geri tuşuyla dönünce tarayıcı eski (iskeletli) sayfayı göstermesin.
  window.addEventListener("pageshow", function (e) { if (e.persisted) location.reload(); });

  // -- durum değiştirme: yanlış dokunuşa karşı onay
  document.addEventListener("submit", function (e) {
    var f = e.target;
    var onay = f.getAttribute("data-onay");
    if (onay && !window.confirm(onay)) { e.preventDefault(); return; }
    if (!f.closest(".urun-karti")) { if (!e.defaultPrevented && f.method === "post") iskeletGoster(); return; }

    // Ürün kartı: listede kalarak kaydet, kartı sunucunun cevabıyla yenile.
    e.preventDefault();
    var kart = f.closest(".urun-karti");
    kart.classList.add("isleniyor");
    fetch(f.action, { method: "POST", body: new FormData(f), credentials: "same-origin",
                      headers: { "X-Requested-With": "fetch" } })
      .then(function (y) { return y.json().catch(function () { throw new Error(); }); })
      .then(function (v) {
        var gecici = document.createElement("div");
        gecici.innerHTML = v.kart.trim();
        kart.replaceWith(gecici.firstElementChild);
        goster(v.mesaj, !v.tamam);
      })
      .catch(function () {
        kart.classList.remove("isleniyor");
        goster("Kaydedilemedi — bağlantıyı kontrol edin.", true);
      });
  });

  // Fiyat değişince Kaydet görünür kalsın (kutudan çıkınca kaybolmasın).
  document.addEventListener("input", function (e) {
    var f = e.target.closest(".fiyat-form");
    if (f) f.classList.add("degisti");
  });

  // -- klavye kuralı: odaklanan kutu klavyenin altında kalmasın.
  document.addEventListener("focusin", function (e) {
    var el = e.target;
    if (!el.matches("input, textarea")) return;
    setTimeout(function () {
      var vv = window.visualViewport;
      var r = el.getBoundingClientRect();
      var gorunen = vv ? vv.height : window.innerHeight;
      if (r.bottom > gorunen - 12 || r.top < 60) el.scrollIntoView({ block: "center", behavior: "smooth" });
    }, 300);
  });
})();
