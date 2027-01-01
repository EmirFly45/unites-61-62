/* Service worker : met l'application et ses données en cache pour le mode hors ligne.
   Incrémenter VERSION (et version dans config.js) à chaque mise en ligne pour forcer la mise à jour des appareils. */
const VERSION = "v0.3.15";   // garder le même numéro dans config.js (version)
const CACHE = "u6162-" + VERSION;
const FICHIERS = [
  "./", "index.html", "manifest.webmanifest", "config.js",
  "css/style.css", "css/animations.css",
  "js/app.js", "js/animation.js", "js/coeur-geo.js", "js/rythmes.js", "js/qr.js", "js/correction.js", "js/vendor/qrcode.js",
  "icons/icon.svg", "icons/icon-192.png", "icons/icon-512.png",
  "data/accueil.json", "data/ares.json", "data/partage.json",
  "data/plans/u61.json", "data/plans/u62.json", "data/plans/etage6.svg",
  "data/pocket/index.json", "data/pocket/traitements.json", "data/qcm/index.json",
  "data/pocket/interventions.json", "data/pocket/rythmes.json",
  "data/pocket/planches/angioplastie-ballonnet.png",
  "data/pocket/planches/angioplastie-stent.png",
  "data/pocket/planches/aorte-anevrisme.png",
  "data/pocket/planches/aorte-normale.png",
  "data/pocket/planches/artere-caillot.png",
  "data/pocket/planches/artere-plaque.png",
  "data/pocket/planches/artere-saine.png",
  "data/pocket/planches/artere-stenose.png",
  "data/pocket/planches/arteres.png",
  "data/pocket/planches/catheterisme.png",
  "data/pocket/planches/coeur-coupe.png",
  "data/pocket/planches/coeur-face.png",
  "data/pocket/planches/coeur-face-radio.png",
  "data/pocket/planches/conduction-nav.png",
  "data/pocket/planches/conduction-oreillettes.png",
  "data/pocket/planches/conduction-ventricules.png",
  "data/pocket/planches/endocardite-zoom.png",
  "data/pocket/planches/endocardite.png",
  "data/pocket/planches/poumons-plevre.png",
  "data/pocket/planches/poumons-tumeur.png",
  "data/pocket/planches/stent-en-place.png",
  "data/pocket/planches/valve-calcifiee.png",
  "data/pocket/planches/valves-protheses.png",
  "data/pocket/planches/valves.png",
  "data/pocket/animations/amputation.svg",
  "data/pocket/animations/anevrisme-aorte.svg",
  "data/pocket/animations/angioplastie-stent.svg",
  "data/pocket/animations/anatomie-coeur.svg",
  "data/pocket/animations/bentall.svg",
  "data/pocket/animations/coronarographie.svg",
  "data/pocket/animations/endarteriectomie.svg",
  "data/pocket/animations/endocardite.svg",
  "data/pocket/animations/fogarty.svg",
  "data/pocket/animations/greffe-cardiaque.svg",
  "data/pocket/animations/heartmate.svg",
  "data/pocket/animations/lobectomie.svg",
  "data/pocket/animations/mediastinoscopie.svg",
  "data/pocket/animations/pneumectomie.svg",
  "data/pocket/animations/pontage-arteriel-mi.svg",
  "data/pocket/animations/pontage-coronarien.svg",
  "data/pocket/animations/pontage-femoral.svg",
  "data/pocket/animations/remplacement-valve-aortique.svg",
  "data/pocket/animations/ross.svg",
  "data/pocket/animations/segmentectomie.svg",
  "data/pocket/animations/talcage.svg",
  "data/pocket/animations/tirone-david.svg",
  "data/pocket/animations/wedge.svg"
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
  // Vidéos : laissées au navigateur (lecture par morceaux), pas mises en cache.
  if (/\.mp4$/.test(new URL(req.url).pathname)) return;
  // Maquettes 3D et leurs modèles : réseau d'abord (toujours la dernière version), cache seulement hors ligne.
  if (/\/(maquette|modeles3d)\//.test(new URL(req.url).pathname)) {
    e.respondWith((async () => {
      const cache = await caches.open(CACHE);
      try {
        const rep = await fetch(req, { cache: "no-cache" });
        if (rep && rep.ok) cache.put(req, rep.clone());
        return rep;
      } catch {
        return (await cache.match(req, { ignoreSearch: true })) || new Response("", { status: 504, statusText: "Hors ligne" });
      }
    })());
    return;
  }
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
