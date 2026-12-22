/* Service worker : met l'application et ses données en cache pour le mode hors ligne.
   Incrémenter VERSION à chaque mise en ligne pour forcer la mise à jour des appareils. */
const VERSION = "v0.1.9";
const CACHE = "u6162-" + VERSION;
const FICHIERS = [
  "./", "index.html", "manifest.webmanifest", "config.js",
  "css/style.css",
  "js/app.js", "js/qr.js", "js/correction.js", "js/vendor/qrcode.js",
  "icons/icon.svg", "icons/icon-192.png", "icons/icon-512.png",
  "data/accueil.json", "data/ares.json", "data/partage.json",
  "data/plans/u61.json", "data/plans/u62.json", "data/plans/etage6.svg",
  "data/pocket/index.json", "data/pocket/traitements.json", "data/qcm/index.json"
];

self.addEventListener("install", (e) => {
  e.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    // Fichier par fichier : un fichier absent ne bloque pas toute l'installation.
    await Promise.all(FICHIERS.map((f) => cache.add(f).catch(() => null)));
    // config.local.js est facultatif (non versionné).
    await cache.add("config.local.js").catch(() => null);
    self.skipWaiting();
  })());
});

self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    const cles = await caches.keys();
    await Promise.all(cles.filter((k) => k.startsWith("u6162-") && k !== CACHE).map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

// Stratégie « cache d'abord, puis mise à jour en arrière-plan » pour les fichiers du site.
self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== self.location.origin) return;
  e.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const enCache = await cache.match(req, { ignoreSearch: true });
    const reseau = fetch(req).then((rep) => {
      if (rep && rep.ok) cache.put(req, rep.clone());
      return rep;
    }).catch(() => null);
    if (enCache) { e.waitUntil(reseau); return enCache; }
    const rep = await reseau;
    if (rep) return rep;
    if (req.mode === "navigate") return (await cache.match("index.html")) || Response.error();
    return new Response("", { status: 504, statusText: "Hors ligne" });
  })());
});
