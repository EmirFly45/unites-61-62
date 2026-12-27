/* Rythmes cardiaques : cœur anatomique animé synchronisé avec un ECG en temps réel.
   Aucun contenu médical ici : les textes viennent de data/pocket/rythmes.json.
   Le moteur génère des événements (ondes P, QRS) selon le rythme choisi ; le cœur et l'ECG
   lisent les mêmes événements, ce qui garantit la synchronisation. */
(function () {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";
  const DECALAGE = 100; // le cœur est dessiné dans un repère propre, décalé pour laisser la place aux noms
  const DY = 30; // décalage vertical : place pour les branches de la crosse de l'aorte

  /* ---------- Générateur pseudo-aléatoire reproductible ---------- */
  function alea(graine) {
    let a = graine >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  /* ---------- Modèles de rythme : produisent des ondes P et des QRS ----------
     P : { t, conduite }   QRS : { t, large, rr }   */
  function creerModele(id) {
    const r = alea(7);
    const P = [], Q = [];
    let t = 0.4, k = 0, tv = 0.8, dernierQ = 0;
    const m = { P, Q, fond: null, fibrillationOreillettes: false, fibrillationVentricules: false, flutter: false };

    function ajouterQ(tq, large) {
      Q.push({ t: tq, large: !!large, rr: dernierQ ? tq - dernierQ : 0.8 });
      dernierQ = tq;
    }
    function sinus(fc, pr) {
      const rr = (60 / fc) * (1 + 0.03 * (r() - 0.5));
      P.push({ t, conduite: true }); ajouterQ(t + pr, false); t += rr;
    }

    const etapes = {
      "sinusal": () => sinus(72, 0.16),
      "tachycardie-sinusale": () => sinus(125, 0.13),
      "bradycardie-sinusale": () => sinus(46, 0.17),
      "extrasystole-auriculaire": () => {
        const rr = 60 / 70;
        if (k % 5 === 3) { // P prématurée, conduite, puis le nœud sinusal repart de cette P
          const tp = t - rr + 0.62 * rr;
          P.push({ t: tp, conduite: true, prematuree: true }); ajouterQ(tp + 0.15, false); t = tp + rr;
        } else { P.push({ t, conduite: true }); ajouterQ(t + 0.16, false); t += rr; }
        k++;
      },
      "extrasystole-ventriculaire": () => {
        const rr = 60 / 70;
        if (k % 4 === 3) { // QRS large prématuré ; l'onde P suivante est masquée et non conduite : repos compensateur
          ajouterQ(dernierQ + 0.58 * rr, true); t += rr;
        } else { P.push({ t, conduite: true }); ajouterQ(t + 0.16, false); t += rr; }
        k++;
      },
      "fibrillation-auriculaire": () => {
        const rr = 0.42 + r() * 0.62;
        ajouterQ(t, false); t += rr;
      },
      "flutter": () => {
        // ondes F toutes les 0,2 s ; une sur deux est conduite
        P.push({ t, conduite: true, flutter: true }); P.push({ t: t + 0.2, conduite: false, flutter: true });
        ajouterQ(t + 0.26, false); t += 0.4;
      },
      "tachycardie-ventriculaire": () => { ajouterQ(t, true); t += 60 / 175; },
      "fibrillation-ventriculaire": () => { t += 1; },
      "bav1": () => sinus(68, 0.32),
      "bav2-mobitz1": () => {
        const pr = [0.16, 0.25, 0.31][k % 4];
        if (k % 4 === 3) P.push({ t, conduite: false }); else { P.push({ t, conduite: true }); ajouterQ(t + pr, false); }
        t += 0.8; k++;
      },
      "bav2-mobitz2": () => {
        if (k % 3 === 2) P.push({ t, conduite: false }); else { P.push({ t, conduite: true }); ajouterQ(t + 0.17, false); }
        t += 0.78; k++;
      },
      "bav3": () => {
        // oreillettes à 82/min, échappement ventriculaire indépendant à 36/min
        P.push({ t, conduite: false, dissociee: true }); t += 60 / 82;
        while (tv < t) { ajouterQ(tv, true); tv += 60 / 36; }
      }
    };
    const etape = etapes[id] || etapes.sinusal;
    if (id === "fibrillation-auriculaire") m.fibrillationOreillettes = true;
    if (id === "fibrillation-ventriculaire") m.fibrillationVentricules = true;
    if (id === "flutter") m.flutter = true;
    m.remplir = function (jusqua) { let garde = 0; while (t < jusqua && garde++ < 500) etape(); };
    m.nettoyer = function (avant) {
      while (P.length > 2 && P[1].t < avant) P.shift();
      while (Q.length > 2 && Q[1].t < avant) Q.shift();
    };
    return m;
  }

  /* ---------- Formes de l'ECG (en millivolts) ---------- */
  function gauss(x, c, l) { const d = (x - c) / l; return Math.exp(-0.5 * d * d); }
  function dureeQT(rr) { return Math.min(0.46, Math.max(0.26, 0.4 * Math.sqrt(Math.max(rr, 0.3) / 1))); }

  function fondEcg(m, t) {
    if (m.fibrillationOreillettes) return 0.045 * Math.sin(2 * Math.PI * 6.3 * t) + 0.035 * Math.sin(2 * Math.PI * 8.7 * t + 1.3) + 0.02 * Math.sin(2 * Math.PI * 11.1 * t + 0.4);
    if (m.flutter) { const f = (t * 5) % 1; return -0.22 * (f < 0.75 ? f / 0.75 : 1 - (f - 0.75) / 0.25) + 0.11; }
    if (m.fibrillationVentricules) {
      const amp = 0.35 + 0.2 * Math.sin(2 * Math.PI * 0.35 * t);
      return amp * (Math.sin(2 * Math.PI * 4.6 * t) + 0.6 * Math.sin(2 * Math.PI * 6.9 * t + 0.8) + 0.3 * Math.sin(2 * Math.PI * 3.1 * t + 2));
    }
    return 0;
  }

  // Renvoie la tension et l'onde dominante ("P", "QRS", "T" ou "")
  function ecg(m, t) {
    let v = fondEcg(m, t), onde = "", poids = 0.02;
    for (const p of m.P) {
      if (p.flutter || t < p.t - 0.1 || t > p.t + 0.25) continue;
      const g = gauss(t, p.t + 0.05, 0.022);
      v += (p.prematuree ? 0.11 : 0.15) * g;
      if (g > poids) { poids = g; onde = "P"; }
    }
    for (const q of m.Q) {
      if (t < q.t - 0.1 || t > q.t + 0.7) continue;
      const qt = dureeQT(q.rr);
      let gq, gt;
      if (q.large) {
        gq = gauss(t, q.t + 0.06, 0.035);
        v += 1.0 * gq - 0.65 * gauss(t, q.t + 0.13, 0.03);
        gt = gauss(t, q.t + 0.36, 0.06); v -= 0.4 * gt;
        gq = Math.max(gq, gauss(t, q.t + 0.13, 0.03));
      } else {
        gq = gauss(t, q.t + 0.04, 0.012);
        v += -0.1 * gauss(t, q.t + 0.016, 0.008) + 1.1 * gq - 0.25 * gauss(t, q.t + 0.066, 0.01);
        gq = Math.max(gq, gauss(t, q.t + 0.016, 0.008), gauss(t, q.t + 0.066, 0.01));
        gt = gauss(t, q.t + qt - 0.09, 0.045); v += 0.3 * gt;
      }
      if (gq > poids) { poids = gq; onde = "QRS"; }
      if (gt > poids) { poids = gt; onde = "T"; }
    }
    return { v, onde };
  }

  /* ---------- État mécanique du cœur à l'instant t ---------- */
  function lisse(x) { return x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x); }
  function cloche(x) { return x <= 0 || x >= 1 ? 0 : Math.sin(Math.PI * x); }

  function etatCoeur(m, t) {
    const e = { a: 0, systole: 0, ouvAV: 1, ouvSig: 0, phase: "diastole", sa: 0, nav: 0, his: 0 };
    if (m.fibrillationVentricules) {
      e.a = 0.15 * Math.abs(Math.sin(t * 37));
      e.systole = 0.12 * Math.abs(Math.sin(t * 29) * Math.sin(t * 13));
      e.ouvAV = 0.4; e.ouvSig = 0; e.phase = "fv"; e.his = 0.3 + 0.3 * Math.abs(Math.sin(t * 23));
      return e;
    }
    // oreillettes
    if (m.fibrillationOreillettes) {
      e.a = 0.12 * Math.abs(Math.sin(t * 41) * Math.sin(t * 17));
      e.sa = 0.25 + 0.25 * Math.abs(Math.sin(t * 31));
    }
    for (const p of m.P) {
      const d = t - p.t;
      if (d < -0.01 || d > 0.4) continue;
      if (p.flutter) { e.a = Math.max(e.a, 0.45 * cloche((d - 0.02) / 0.16)); e.sa = Math.max(e.sa, cloche(d / 0.18)); continue; }
      e.a = Math.max(e.a, cloche((d - 0.04) / 0.18));
      e.sa = Math.max(e.sa, cloche(d / 0.08));
      if (p.conduite) e.nav = Math.max(e.nav, d > 0.06 && d < 0.3 ? 1 - Math.abs(d - 0.14) / 0.16 : 0);
    }
    // ventricules : dernier QRS commencé
    let q = null;
    for (const x of m.Q) if (x.t <= t) q = x;
    if (q) {
      const d = t - q.t;
      const qt = q.large ? 0.42 : dureeQT(q.rr);
      e.his = q.large ? 0 : cloche(d / 0.09);
      if (q.large) e.his = Math.max(e.his, 0.5 * cloche(d / 0.16));
      if (d < qt + 0.12) {
        e.systole = d < 0.1 ? lisse(d / 0.1) : d < qt - 0.05 ? 1 : 1 - lisse((d - (qt - 0.05)) / 0.15);
        e.ouvAV = d < 0.035 ? 1 - lisse(d / 0.035) : d < qt + 0.06 ? 0 : lisse((d - qt - 0.06) / 0.06);
        e.ouvSig = d < 0.06 ? 0 : d < 0.09 ? lisse((d - 0.06) / 0.03) : d < qt - 0.01 ? 1 : 1 - lisse((d - qt + 0.01) / 0.03);
        e.phase = d < 0.06 ? "contraction" : d < qt ? "ejection" : "relaxation";
      }
    }
    if (e.phase === "diastole" && e.a > 0.2) e.phase = "systoleAuriculaire";
    return e;
  }

  /* ---------- Dessin du cœur (coupe frontale, 4 cavités) ---------- */
  // Géométrie commune à toute l'application (js/coeur-geo.js)
  const COEUR = window.COEUR;
  const C = COEUR.couleurs;
  const GEO = COEUR.geo;
  const FLUX = COEUR.flux.map((f) => ({ d: f.d, couleur: C[f.couleur], sens: f.sens }));

  function el(nom, attrs, parent) {
    const e = document.createElementNS(NS, nom);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function tube(parent, d, bord, interieur, largeur) {
    el("path", { d, fill: "none", stroke: bord, "stroke-width": largeur, "stroke-linecap": "round" }, parent);
    el("path", { d, fill: "none", stroke: interieur, "stroke-width": largeur - 5, "stroke-linecap": "round" }, parent);
  }

  // Un nom avec trait de rappel, dans le repère de l'écran (déjà décalé)
  function nom(parent, x, y, texte, cible, ancre, couleur) {
    const taille = 13, lignes = texte.split("|"), larg = Math.max(...lignes.map((l) => l.length)) * taille * 0.53;
    const haut = lignes.length * (taille + 1);
    const x0 = ancre === "end" ? x - larg : x, y0 = y - taille + 2;
    const cx = cible[0] + DECALAGE, cy = cible[1] + DY;
    const bx = ancre === "end" ? x + 3 : x - 3;
    const by = Math.min(Math.max(cy, y0), y0 + haut - 4);
    el("line", { x1: bx, y1: by, x2: cx, y2: cy, stroke: "#607d8b", "stroke-width": 1 }, parent);
    el("circle", { cx, cy, r: 2.2, fill: "#37474f" }, parent);
    const tx = el("text", { x, y, "text-anchor": ancre, "font-size": taille, fill: couleur || "#263238", "paint-order": "stroke", stroke: "#fff", "stroke-width": 3, "font-weight": 600 }, parent);
    lignes.forEach((l, i) => { const s = el("tspan", { x, dy: i ? taille + 1 : 0 }, tx); s.textContent = l; });
    return x0;
  }

  /* ---------- Cœur : planche Servier Medical Art (coeur-coupe.png, 383 x 460), animée par-dessus ----------
     La planche n'est pas modifiée. Le tissu de conduction a été extrait de la planche (data/pocket/planches/conduction-*.png)
     pour s'allumer au rythme de l'ECG. Le cœur se resserre légèrement pendant la contraction, le sang avance quand les
     valves sont ouvertes, et l'état des quatre valves est affiché sous le dessin. */
  const PL = "data/pocket/planches/";
  // Trajets mesurés sur la planche (coeur-coupe.png, 383 x 460) :
  // veine cave supérieure x 56-108, veine cave inférieure x 51-107, tronc pulmonaire x 181-295 / y 90-152.
  // Le départ du tronc pulmonaire (devant la racine de l'aorte) n'est pas dessiné sur cette coupe : le trajet est montré en pointillés.
  const FLUX_PL = [
    { d: "M82 58 L82 150 L84 226", couleur: "#1e56c8", sens: "in", n: 3 },
    { d: "M80 452 L81 400 L84 334", couleur: "#1e56c8", sens: "in", n: 3 },
    { d: "M80 262 C96 284 116 306 134 330 C150 352 164 372 182 388", couleur: "#1e56c8", sens: "in", n: 3 },
    { d: "M150 396 C166 370 174 336 178 300 C182 262 184 220 186 180 C188 150 192 128 206 122 L240 120 L292 117", couleur: "#1e56c8", sens: "out", n: 5, guide: true },
    { d: "M344 184 L300 196 L262 210", couleur: "#d32f2f", sens: "in", n: 3 },
    { d: "M258 214 C252 246 256 280 296 362", couleur: "#d32f2f", sens: "in", n: 3 },
    { d: "M300 380 C272 330 220 280 180 236 C152 196 146 150 150 100 C156 50 196 22 252 22", couleur: "#d32f2f", sens: "out", n: 4 }
  ];

  function nomPl(parent, x, y, texte, cible, ancre, couleur) {
    const taille = 13, lignes = texte.split("|");
    const larg = Math.max(...lignes.map((l) => l.length)) * taille * 0.53, haut = lignes.length * (taille + 1);
    const y0 = y - taille + 2, bx = ancre === "end" ? x + 3 : x - 3;
    const by = Math.min(Math.max(cible[1], y0), y0 + haut - 4);
    el("line", { x1: bx, y1: by, x2: cible[0], y2: cible[1], stroke: "#fff", "stroke-width": 3, opacity: 0.9 }, parent);
    el("line", { x1: bx, y1: by, x2: cible[0], y2: cible[1], stroke: "#37474f", "stroke-width": 1.1 }, parent);
    el("circle", { cx: cible[0], cy: cible[1], r: 2.6, fill: "#263238", stroke: "#fff", "stroke-width": 1 }, parent);
    const tx = el("text", { x, y, "text-anchor": ancre, "font-size": taille, fill: couleur || "#263238", "paint-order": "stroke", stroke: "#fff", "stroke-width": 3.5, "font-weight": 600 }, parent);
    lignes.forEach((l, i) => { const t = el("tspan", { x, dy: i ? taille + 1 : 0 }, tx); t.textContent = l; });
    return larg;
  }

  function dessinerCoeur(svg) {
    svg.setAttribute("viewBox", "-150 -8 690 476");
    el("rect", { x: -150, y: -8, width: 690, height: 476, fill: "#fff" }, svg);
    const coeur = el("g", {}, svg);
    const img = (f, extra) => el("image", Object.assign({ href: PL + f, x: 0, y: 0, width: 383, height: 460, preserveAspectRatio: "none" }, extra || {}), coeur);
    img("coeur-coupe.png");
    const cOreil = img("conduction-oreillettes.png", { opacity: 0 });
    const cNav = img("conduction-nav.png", { opacity: 0 });
    const cVent = img("conduction-ventricules.png", { opacity: 0 });
    const halo = el("circle", { cx: 74, cy: 210, r: 14, fill: "#fff59d", opacity: 0 }, coeur);
    // Trajet du sang pauvre en oxygène vers l'artère pulmonaire : tracé discret, toujours visible.
    const gGuide = el("g", { fill: "none", "stroke-linecap": "round" }, coeur);
    FLUX_PL.filter((f) => f.guide).forEach((f) => {
      el("path", { d: f.d, stroke: "#fff", "stroke-width": 5, opacity: 0.7 }, gGuide);
      el("path", { d: f.d, stroke: f.couleur, "stroke-width": 2.4, "stroke-dasharray": "5 6", opacity: 0.85 }, gGuide);
    });
    const gFlux = el("g", { class: "ry-flux" }, coeur);
    const flux = FLUX_PL.map((f) => {
      const chemin = el("path", { d: f.d, fill: "none", stroke: "none" }, gFlux);
      // Globules de sang qui avancent dans le vaisseau (comme dans les animations des opérations)
      const bleu = /1e56c8|1e3f91|blue/i.test(f.couleur);
      const fonce = bleu ? "#0d2d74" : "#6d0c0c", clair = bleu ? "#8fb0f0" : "#ff8a80";
      const nb = (f.n || 3) * 5;
      const fleches = Array.from({ length: nb }, (_, i) => {
        const g = el("g", {}, gFlux);
        const r = 3.6 + ((i * 53) % 5) * 0.18, dec = (((i * 37) % 9) - 4) / 4 * 2.6;
        const inner = el("g", { transform: "translate(0 " + dec.toFixed(2) + ") rotate(" + (((i * 71) % 40) - 20) + ")" }, g);
        el("ellipse", { rx: r + 0.9, ry: r * 0.62 + 0.9, fill: "#fff", opacity: 0.85 }, inner);
        el("ellipse", { rx: r, ry: r * 0.62, fill: f.couleur, stroke: fonce, "stroke-width": 0.6 }, inner);
        el("ellipse", { rx: r * 0.45, ry: r * 0.25, fill: fonce, opacity: 0.35 }, inner);
        el("ellipse", { cx: -r * 0.35, cy: -r * 0.22, rx: r * 0.3, ry: r * 0.14, fill: clair, opacity: 0.8 }, inner);
        g.dataset.jit = ((((i * 29) % 7) - 3) * 0.13 / nb).toFixed(4);
        return g;
      });
      el("path", { d: f.d, fill: "none", stroke: f.couleur, "stroke-width": 7, "stroke-linecap": "round", opacity: 0.18 }, gFlux).parentNode.insertBefore(gFlux.lastChild, chemin);
      return { f, chemin, fleches, pts: null, decalage: 0, op: 0 };
    });
    function echantillonner(x) {
      const L = x.chemin.getTotalLength(), n = 80; x.pts = [];
      for (let i = 0; i <= n; i++) { const p = x.chemin.getPointAtLength(L * i / n); x.pts.push([p.x, p.y]); }
      x.L = L;
    }

    const noms = el("g", { class: "noms" }, svg);
    const G = "end", D = "start", xg = -8, xd = 392;
    nomPl(noms, xg, 40, "veine cave|supérieure", [80, 70], G, "#1e3f91");
    nomPl(noms, xg, 120, "nœud sinusal", [74, 210], G);
    nomPl(noms, xg, 160, "oreillette|droite", [96, 262], G, "#1e3f91");
    nomPl(noms, xg, 214, "nœud auriculo-|ventriculaire", [122, 255], G);
    nomPl(noms, xg, 268, "valve|tricuspide", [112, 300], G);
    nomPl(noms, xg, 330, "ventricule|droit", [160, 384], G, "#1e3f91");
    nomPl(noms, xg, 420, "veine cave|inférieure", [112, 440], G, "#1e3f91");
    nomPl(noms, xd, 20, "aorte", [232, 30], D, "#7f1010");
    nomPl(noms, xd, 72, "tronc pulmonaire|(vers les poumons)", [262, 118], D, "#1e3f91");
    el("text", { x: 194, y: 206, "font-size": 11, "font-style": "italic", "font-weight": 600, fill: "#1e3f91", "paint-order": "stroke", stroke: "#fff", "stroke-width": 3.5 }, noms).textContent = "vers le tronc pulmonaire";
    nomPl(noms, xd, 130, "veines|pulmonaires", [340, 186], D, "#7f1010");
    nomPl(noms, xd, 180, "oreillette|gauche", [252, 206], D, "#7f1010");
    nomPl(noms, xd, 226, "valve aortique", [176, 232], D);
    nomPl(noms, xd, 252, "valve mitrale", [246, 276], D);
    nomPl(noms, xd, 284, "faisceau de His|et ses branches", [196, 296], D);
    nomPl(noms, xd, 330, "ventricule|gauche", [296, 360], D, "#7f1010");
    nomPl(noms, xd, 376, "septum", [228, 366], D);
    nomPl(noms, xd, 420, "pointe (apex)", [330, 440], D);
    el("text", { x: 536, y: 462, "text-anchor": "end", "font-size": 8.5, fill: "#78909c" }, svg).textContent = "Illustration : Servier Medical Art, CC BY 4.0, adaptée";

    // État des valves, sous le dessin
    const panneau = document.createElement("div");
    panneau.className = "ry-valves";
    panneau.setAttribute("aria-label", "État des valves");
    const NOMS_V = [["tricuspide", "Tricuspide"], ["mitrale", "Mitrale"], ["pulmonaire", "Pulmonaire"], ["aortique", "Aortique"]];
    panneau.innerHTML = NOMS_V.map(([k, n]) => '<span data-v="' + k + '"><b>' + n + "</b> <i></i></span>").join("");
    const scene = svg.parentNode;
    scene.parentNode.insertBefore(panneau, scene.nextSibling);
    const puces = {};
    NOMS_V.forEach(([k]) => { puces[k] = panneau.querySelector('[data-v="' + k + '"]'); });
    function etatValve(k, ouverte) {
      const p = puces[k], txt = ouverte ? "ouverte" : "fermée";
      if (p.dataset.etat === txt) return;
      p.dataset.etat = txt; p.className = ouverte ? "ouverte" : "fermee"; p.querySelector("i").textContent = txt;
    }

    function majFlux(e, dt) {
      const entree = e.ouvAV > 0.5 ? (0.35 + 1.6 * e.a) : 0, sortie = e.ouvSig > 0.5 ? 1.3 : 0;
      for (const x of flux) {
        if (!x.pts) echantillonner(x);
        const actif = x.f.sens === "in" ? entree : sortie;
        const cible = actif > 0 ? 1 : 0;
        x.op = dt ? x.op + (cible - x.op) * Math.min(1, dt / 0.06) : cible;
        x.decalage = (x.decalage + actif * dt * 230 / x.L) % 1;
        x.fleches.forEach((g, i) => {
          const u = (x.decalage + i / x.fleches.length + 1 + parseFloat(g.dataset.jit)) % 1, k = u * (x.pts.length - 1), j = Math.min(x.pts.length - 2, Math.floor(k));
          const a = x.pts[j], b = x.pts[j + 1], f = k - j;
          const px = a[0] + (b[0] - a[0]) * f, py = a[1] + (b[1] - a[1]) * f;
          const ang = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI;
          g.setAttribute("transform", "translate(" + px.toFixed(1) + " " + py.toFixed(1) + ") rotate(" + ang.toFixed(0) + ")");
          g.setAttribute("opacity", (x.op * Math.min(1, u * 6, (1 - u) * 6)).toFixed(2));
        });
      }
    }

    return function maj(e, remplissage, dt) {
      majFlux(e, dt || 0);
      // le cœur se resserre un peu pendant la contraction des ventricules (et à peine pendant celle des oreillettes)
      const s = 1.012 - 0.03 * e.systole - 0.008 * e.a - 0.01 * (1 - remplissage);
      coeur.setAttribute("transform", "translate(210 300) scale(" + s.toFixed(4) + ") translate(-210 -300)");
      cOreil.setAttribute("opacity", (0.95 * e.sa).toFixed(2));
      halo.setAttribute("opacity", (0.6 * e.sa).toFixed(2));
      cNav.setAttribute("opacity", (0.95 * Math.max(e.nav, e.his)).toFixed(2));
      cVent.setAttribute("opacity", (0.95 * e.his).toFixed(2));
      etatValve("tricuspide", e.ouvAV > 0.5); etatValve("mitrale", e.ouvAV > 0.5);
      etatValve("pulmonaire", e.ouvSig > 0.5); etatValve("aortique", e.ouvSig > 0.5);
    };
  }

  /* ---------- ECG sur canvas ---------- */
  const COULEUR_ONDE = { P: "#1565c0", QRS: "#c62828", T: "#2e7d32", "": "#212121" };
  const FENETRE = 5; // secondes visibles

  function dessinerEcg(ctx, m, t, l, h) {
    ctx.clearRect(0, 0, l, h);
    ctx.fillStyle = "#fffafa"; ctx.fillRect(0, 0, l, h);
    const pxS = l / FENETRE, pxMv = h / 3.2, base = h * 0.6;
    // grille : petits carreaux 0,04 s / 0,1 mV ; grands 0,2 s / 0,5 mV
    const debut = t - FENETRE;
    ctx.lineWidth = 1;
    for (let s = Math.ceil(debut / 0.04) * 0.04; s <= t; s += 0.04) {
      const x = Math.round((s - debut) * pxS) + 0.5, grand = Math.abs(s / 0.2 - Math.round(s / 0.2)) < 0.01;
      ctx.strokeStyle = grand ? "#f3b1b1" : "#fbe0e0";
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
    }
    for (let mv = -3; mv <= 3; mv += 0.1) {
      const y = Math.round(base - mv * pxMv) + 0.5;
      if (y < 0 || y > h) continue;
      ctx.strokeStyle = Math.abs(mv * 2 - Math.round(mv * 2)) < 0.01 ? "#f3b1b1" : "#fbe0e0";
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(l, y); ctx.stroke();
    }
    // tracé coloré selon l'onde
    ctx.lineWidth = 2.2; ctx.lineJoin = "round";
    let couleur = null, px = 0, py = 0;
    const pas = Math.max(1, Math.round(l / 700));
    for (let x = 0; x <= l; x += pas) {
      const s = debut + x / pxS, r = ecg(m, s), y = base - r.v * pxMv;
      const c = COULEUR_ONDE[r.onde];
      if (c !== couleur) {
        if (couleur) ctx.stroke();
        ctx.strokeStyle = c; ctx.beginPath(); ctx.moveTo(x === 0 ? x : px, x === 0 ? y : py); couleur = c;
      }
      ctx.lineTo(x, y); px = x; py = y;
    }
    ctx.stroke();
    // curseur « maintenant »
    ctx.fillStyle = "#212121"; ctx.beginPath(); ctx.arc(l - 3, py, 4, 0, 2 * Math.PI); ctx.fill();
    // étiquettes P, QRS, T au-dessus des ondes visibles
    ctx.font = "bold 12px system-ui, sans-serif"; ctx.textAlign = "center";
    for (const p of m.P) {
      if (p.flutter || p.t < debut || p.t > t - 0.06) continue;
      ctx.fillStyle = COULEUR_ONDE.P; ctx.fillText(p.conduite || p.dissociee ? "P" : "P bloquée", (p.t + 0.05 - debut) * pxS, base - 0.45 * pxMv);
    }
    for (const q of m.Q) {
      if (q.t < debut || q.t > t - 0.05) continue;
      ctx.fillStyle = COULEUR_ONDE.QRS; ctx.fillText(q.large ? "QRS large" : "QRS", (q.t + 0.05 - debut) * pxS, base - 1.35 * pxMv);
      const tt = q.t + (q.large ? 0.36 : dureeQT(q.rr) - 0.09);
      if (tt < t - 0.05 && tt > debut) { ctx.fillStyle = COULEUR_ONDE.T; ctx.fillText("T", (tt - debut) * pxS, base - (q.large ? -0.75 : 0.62) * pxMv); }
    }
    if (m.flutter) { ctx.fillStyle = COULEUR_ONDE.P; ctx.textAlign = "left"; ctx.fillText("ondes F en dents de scie", 6, h - 8); }
    if (m.fibrillationOreillettes) { ctx.fillStyle = COULEUR_ONDE.P; ctx.textAlign = "left"; ctx.fillText("pas d'onde P : ligne de base qui tremble", 6, h - 8); }
  }

  const PHASES = {
    diastole: "Diastole : les ventricules se remplissent. Valves mitrale et tricuspide ouvertes, valves aortique et pulmonaire fermées.",
    systoleAuriculaire: "Contraction des oreillettes (onde P) : elles finissent de remplir les ventricules.",
    contraction: "Début de la contraction des ventricules (QRS) : les valves mitrale et tricuspide se ferment.",
    ejection: "Éjection : les valves aortique et pulmonaire s'ouvrent, le sang part vers l'aorte et l'artère pulmonaire.",
    relaxation: "Relâchement (fin de l'onde T) : les valves aortique et pulmonaire se ferment, puis les valves mitrale et tricuspide se rouvrent.",
    fv: "Fibrillation ventriculaire : les ventricules tremblent, aucune éjection. Le cœur ne pompe plus."
  };
  const ONDES = {
    P: "Onde P : les oreillettes se dépolarisent puis se contractent.",
    QRS: "QRS : les ventricules se dépolarisent puis se contractent.",
    T: "Onde T : les ventricules se repolarisent, puis se relâchent.",
    "": "Ligne de base entre deux ondes."
  };

  /* ---------- Montage ---------- */
  function monter(zone, rythmes, echapper, options) {
    const cycle = (options && options.cycle) || null;
    const memo = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } };
    let id = rythmes[0].id;
    zone.innerHTML =
      '<div class="ry-barre">' +
      '<label class="ry-champ">Rythme <select class="ry-choix">' +
      [...new Set(rythmes.map((r) => r.groupe))].map((g) => '<optgroup label="' + echapper(g) + '">' +
        rythmes.filter((r) => r.groupe === g).map((r) => '<option value="' + echapper(r.id) + '">' + echapper(r.nom) + "</option>").join("") + "</optgroup>").join("") +
      "</select></label>" +
      '<label class="ry-champ">Vitesse <select class="ry-vitesse"><option value="0.25">× 0,25</option><option value="0.5">× 0,5</option><option value="1" selected>× 1 (temps réel)</option></select></label>' +
      '<button type="button" class="ry-lecture" aria-pressed="true">Pause</button></div>' +
      (cycle ? '<div class="ry-phases" role="group" aria-label="Aller à une phase du cycle cardiaque">' +
        cycle.phases.map((ph, i) => '<button type="button" data-phase="' + echapper(ph.id) + '"><b>' + (i + 1) + "</b> " + echapper(ph.court) + "</button>").join("") + "</div>" : "") +
      '<div class="ry-scene"><svg class="ry-coeur" viewBox="-150 -8 690 476" role="img" aria-label="Cœur en coupe animé (planche Servier Medical Art)"></svg></div>' +
      '<p class="ry-phase" aria-live="off"></p>' +
      '<label class="ry-option"><input type="checkbox" class="ry-avec-ecg" checked> Afficher l\'ECG synchronisé</label>' +
      '<div class="ry-bloc-ecg"><canvas class="ry-ecg" height="170" aria-label="Électrocardiogramme animé"></canvas>' +
      '<p class="ry-onde"></p></div>' +
      '<div class="ry-jauge"><span>Remplissage du ventricule gauche</span><div class="ry-barre-jauge"><div class="ry-niveau"></div></div></div>' +
      '<div class="ry-legende"><span class="lfb">●</span> sang pauvre en oxygène <span class="lfr">●</span> sang riche en oxygène <span class="lp">P</span> oreillettes <span class="lq">QRS</span> ventricules <span class="lt">T</span> repolarisation <span class="lc">jaune lumineux</span> influx électrique (tissu de conduction)</div>' +
      '<div class="ry-boutons"><button type="button" class="ry-noms">Masquer les noms (s\'auto-tester)</button>' +
      '<button type="button" class="ry-agrandir" aria-pressed="false">Agrandir le dessin</button></div>';
    const svg = zone.querySelector(".ry-coeur"), canvas = zone.querySelector(".ry-ecg"), ctx = canvas.getContext("2d");
    const champPhase = zone.querySelector(".ry-phase"), champOnde = zone.querySelector(".ry-onde"), niveau = zone.querySelector(".ry-niveau");
    const choix = zone.querySelector(".ry-choix"), vitesse = zone.querySelector(".ry-vitesse"), lecture = zone.querySelector(".ry-lecture");
    const boutonNoms = zone.querySelector(".ry-noms"), scene = zone.querySelector(".ry-scene");
    const maj = dessinerCoeur(svg);
    const boutonsPhase = [...zone.querySelectorAll(".ry-phases button")];
    const avecEcg = zone.querySelector(".ry-avec-ecg"), blocEcg = zone.querySelector(".ry-bloc-ecg");
    const textesPhase = {};
    if (cycle) cycle.phases.forEach((ph) => { textesPhase[ph.id] = ph.texte; });
    if (cycle && cycle.fv) textesPhase.fv = cycle.fv;

    let modele, t, remplissage = 0.7, enPause = false, dernier = null, raf = 0, rappel = null;
    function choisir(nouvel) {
      id = nouvel; modele = creerModele(id); t = FENETRE + 1; modele.remplir(t + 1); remplissage = 0.7;
      choix.value = id;
      if (rappel) rappel(id);
      if (enPause) image(0);
    }
    function taille() {
      const l = Math.max(280, Math.round(canvas.clientWidth || zone.clientWidth || 600));
      const r = window.devicePixelRatio || 1;
      if (canvas.width !== Math.round(l * r)) { canvas.width = Math.round(l * r); canvas.height = Math.round(170 * r); }
      ctx.setTransform(r, 0, 0, r, 0, 0);
      return l;
    }
    function image(dt) {
      const l = taille();
      const e = etatCoeur(modele, t);
      maj(e, remplissage, dt);
      if (avecEcg.checked) dessinerEcg(ctx, modele, t, l, 170);
      champPhase.textContent = textesPhase[e.phase] || PHASES[e.phase];
      boutonsPhase.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.phase === e.phase)));
      champOnde.textContent = ONDES[ecg(modele, t - 0.02).onde];
      niveau.style.width = Math.round(remplissage * 100) + "%";
    }
    function boucle(maintenant) {
      if (dernier === null) dernier = maintenant;
      const dt = Math.min(0.05, (maintenant - dernier) / 1000) * parseFloat(vitesse.value);
      dernier = maintenant;
      if (!enPause) {
        t += dt;
        modele.remplir(t + 1); modele.nettoyer(t - FENETRE - 1);
        const e = etatCoeur(modele, t);
        // remplissage : passif quand les valves auriculo-ventriculaires sont ouvertes, chasse auriculaire, vidange à l'éjection
        if (e.ouvSig > 0.5) remplissage -= (remplissage - 0.38) * dt / 0.09;
        else if (e.ouvAV > 0.5) remplissage += (0.78 - remplissage) * dt / 0.16 * (remplissage < 0.78 ? 1 : 0) + 0.9 * e.a * dt;
        if (modele.fibrillationVentricules) remplissage += (0.95 - remplissage) * dt / 2;
        remplissage = Math.max(0.3, Math.min(1, remplissage));
        image(dt);
      }
      raf = requestAnimationFrame(boucle);
    }
    choix.addEventListener("change", () => choisir(choix.value));
    // Pas à pas : se placer dans le dernier battement complet, à la phase demandée, et mettre en pause
    function allerPhase(ph) {
      if (modele.fibrillationVentricules) { champPhase.textContent = textesPhase.fv || PHASES.fv; return; }
      const qs = modele.Q.filter((q) => q.t <= t - 0.9);
      const q = qs[qs.length - 1] || modele.Q.filter((x) => x.t <= t).pop();
      if (!q) return;
      const qt = q.large ? 0.42 : dureeQT(q.rr);
      const pAvant = modele.P.filter((p) => p.t < q.t && !p.flutter).pop();
      const qSuiv = modele.Q.find((x) => x.t > q.t);
      const finRelax = q.t + qt + 0.13, debut = qSuiv ? qSuiv.t - 0.2 : q.t + qt + 0.5;
      const cibles = {
        contraction: [q.t + 0.03, 1], ejection: [q.t + (0.09 + qt - 0.01) / 2, 0.6], relaxation: [q.t + qt + 0.035, 0.4],
        diastole: [Math.min(finRelax + 0.08, (finRelax + debut) / 2), 0.65],
        systoleAuriculaire: pAvant && !modele.fibrillationOreillettes && q.t - pAvant.t < 0.5 ? [pAvant.t + 0.13, 0.9] : null
      };
      enPause = true; lecture.textContent = "Lecture"; lecture.setAttribute("aria-pressed", "false");
      if (!cibles[ph]) { image(0); champPhase.textContent = cycle.sansOreillettes; return; }
      t = cibles[ph][0]; remplissage = cibles[ph][1];
      image(0);
    }
    boutonsPhase.forEach((b) => b.addEventListener("click", () => allerPhase(b.dataset.phase)));
    avecEcg.addEventListener("change", () => { blocEcg.hidden = !avecEcg.checked; memo("u6162-ry-ecg", avecEcg.checked ? "oui" : "non"); if (enPause) image(0); });
    if (memo("u6162-ry-ecg") === "non") { avecEcg.checked = false; blocEcg.hidden = true; }
    vitesse.addEventListener("change", () => memo("u6162-ry-vitesse", vitesse.value));
    lecture.addEventListener("click", () => {
      enPause = !enPause; lecture.textContent = enPause ? "Lecture" : "Pause"; lecture.setAttribute("aria-pressed", String(!enPause));
    });
    const appliquerNoms = (cache) => {
      scene.classList.toggle("sans-noms", cache);
      boutonNoms.textContent = cache ? "Afficher les noms" : "Masquer les noms (s'auto-tester)";
    };
    const agrandir = zone.querySelector(".ry-agrandir");
    agrandir.addEventListener("click", () => {
      const grand = scene.classList.toggle("grand");
      agrandir.setAttribute("aria-pressed", String(grand));
      agrandir.textContent = grand ? "Dessin à la taille de l'écran" : "Agrandir le dessin";
    });
    boutonNoms.addEventListener("click", () => { const c = !scene.classList.contains("sans-noms"); appliquerNoms(c); memo("u6162-noms", c ? "non" : "oui"); });
    appliquerNoms(memo("u6162-noms") === "non");
    const v = memo("u6162-ry-vitesse"); if (v) vitesse.value = v;
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) vitesse.value = "0.25";
    choisir(id);
    raf = requestAnimationFrame(boucle);
    return {
      choisir, surChangement(f) { rappel = f; },
      arreter() { cancelAnimationFrame(raf); }
    };
  }

  window.Rythmes = { monter, _test: { creerModele, ecg, etatCoeur, dessinerEcg } };
})();
