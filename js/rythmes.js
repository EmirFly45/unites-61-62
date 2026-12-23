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
  const C = {
    muscle: "#d98b7e", muscleTrait: "#8e4a40", veine: "#3f6fd1", veineClair: "#c9d6f5",
    sang: "#c62828", sangClair: "#f7c9c2", paroi: "#a52a2a", valve: "#fff8ec", valveTrait: "#8d6e63",
    conduction: "#f9a825"
  };
  const GEO = {
    od: "M96 100 C78 116 80 158 104 178 L176 180 C186 150 180 116 160 100 C140 88 112 88 96 100 Z",
    og: "M236 100 C262 88 304 92 318 112 C328 132 322 156 310 168 L240 172 C228 150 226 120 236 100 Z",
    vOut: "M110 176 L312 166 C330 180 342 204 340 232 C338 270 320 302 296 314 C262 324 214 312 172 290 C134 268 106 238 104 208 C103 194 104 184 110 176 Z",
    vd: "M120 186 L176 186 C186 208 198 238 216 266 C182 266 148 250 130 230 C116 214 113 198 120 186 Z",
    vg: "M210 184 L300 178 C312 196 318 228 310 256 C302 282 284 296 266 294 C250 272 230 236 210 198 Z",
    vci: "M107 340 L108 176", vcs: "M118 -30 L118 106",
    tbc: "M246 48 L236 -26", carotide: "M270 38 L270 -28", sousClav: "M292 41 L306 -24",
    aorteDesc: "M332 60 L334 340",
    apDroite: "M232 92 Q176 78 104 80", apGauche: "M238 88 Q266 86 290 94",
    vp1: "M380 118 L316 122", vp2: "M380 152 L318 154",
    aorte: "M216 180 C214 150 208 124 206 100 C204 56 236 34 272 36 C306 38 326 52 332 76",
    troncAP: "M168 186 C172 160 186 130 204 110 C214 98 226 90 238 88",
    voieInter: "M132 102 C150 122 168 150 180 174", bachmann: "M132 102 C176 88 220 96 258 112",
    his: "M182 180 L196 202", brDroite: "M196 202 C200 224 210 246 226 266 C196 266 160 252 136 230",
    brGauche: "M198 202 C214 224 236 252 262 284 C284 292 306 278 322 246"
  };
  // Trajets du sang (flèches animées) : entrée dans les ventricules en diastole, sortie à l'éjection
  const FLUX = [
    { d: "M118 -24 L118 120 C124 150 138 186 148 228", couleur: "#1e56c8", sens: "in" },
    { d: "M107 336 L108 186 C118 200 132 214 146 232", couleur: "#1e56c8", sens: "in" },
    { d: "M150 246 C162 228 168 206 170 184 C176 156 190 126 206 108 C216 98 228 90 238 88 Q266 86 292 94", couleur: "#1e56c8", sens: "out" },
    { d: "M380 120 L318 122 C292 130 278 160 274 186 C272 210 268 232 262 258", couleur: "#d32f2f", sens: "in" },
    { d: "M380 153 L318 155 C296 162 282 180 276 196", couleur: "#d32f2f", sens: "in" },
    { d: "M262 270 C246 242 228 212 216 184 C212 152 206 124 206 100 C204 56 236 34 272 36 C306 38 326 52 332 76 L334 220", couleur: "#d32f2f", sens: "out" }
  ];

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

  function dessinerCoeur(svg) {
    const base = el("g", { transform: "translate(" + DECALAGE + " " + DY + ")" }, svg);
    // derrière le cœur
    tube(base, GEO.aorteDesc, C.paroi, C.sangClair, 24);
    tube(base, GEO.vci, C.veine, C.veineClair, 26);
    tube(base, GEO.apDroite, C.veine, C.veineClair, 15);
    tube(base, GEO.apGauche, C.veine, C.veineClair, 15);
    tube(base, GEO.vp1, C.paroi, C.sangClair, 13);
    tube(base, GEO.vp2, C.paroi, C.sangClair, 13);
    // ventricules (groupe qui se contracte)
    const gV = el("g", {}, base);
    el("path", { d: GEO.vOut, fill: C.muscle, stroke: C.muscleTrait, "stroke-width": 2 }, gV);
    el("path", { d: GEO.vd, fill: C.veineClair, stroke: C.veine, "stroke-width": 1.4 }, gV);
    el("path", { d: GEO.vg, fill: C.sangClair, stroke: C.paroi, "stroke-width": 1.4 }, gV);
    // piliers et cordages
    [[140, 232], [166, 240], [250, 250], [290, 246]].forEach(([x, y]) => el("ellipse", { cx: x, cy: y, rx: 6, ry: 9, fill: "#c87466" }, gV));
    const cordages = el("g", { stroke: "#efe6d6", "stroke-width": 1.1, fill: "none" }, gV);
    const valvesAV = el("g", {}, gV);
    // oreillettes
    const gOD = el("g", {}, base), gOG = el("g", {}, base);
    el("path", { d: GEO.od, fill: C.veineClair, stroke: C.muscle, "stroke-width": 4.5 }, gOD);
    el("path", { d: GEO.og, fill: C.sangClair, stroke: C.muscle, "stroke-width": 4.5 }, gOG);
    // vaisseaux devant
    tube(base, GEO.vcs, C.veine, C.veineClair, 26);
    tube(base, GEO.tbc, C.paroi, C.sangClair, 13);
    tube(base, GEO.carotide, C.paroi, C.sangClair, 10);
    tube(base, GEO.sousClav, C.paroi, C.sangClair, 11);
    tube(base, GEO.aorte, C.paroi, C.sangClair, 26);
    tube(base, GEO.troncAP, C.veine, C.veineClair, 24);
    const valvesSig = el("g", {}, base);
    const gFlux = el("g", { class: "ry-flux" }, base);
    const flux = FLUX.map((f) => {
      const chemin = el("path", { d: f.d, fill: "none", stroke: "none" }, gFlux);
      const fleches = [0, 1, 2, 3].map(() => {
        const g = el("g", {}, gFlux);
        el("path", { d: "M-5 -5.5 L3 0 L-5 5.5", fill: "none", stroke: "#fff", "stroke-width": 5.5, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
        el("path", { d: "M-5 -5.5 L3 0 L-5 5.5", fill: "none", stroke: f.couleur, "stroke-width": 3, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
        return g;
      });
      return { f, chemin, fleches, pts: null, decalage: 0, op: 0 };
    });
    function echantillonner(x) {
      const L = x.chemin.getTotalLength(), n = 80; x.pts = [];
      for (let i = 0; i <= n; i++) { const p = x.chemin.getPointAtLength(L * i / n); x.pts.push([p.x, p.y]); }
      x.L = L;
    }
    // conduction
    const cond = el("g", { fill: "none", "stroke-linecap": "round" }, base);
    const voies = {};
    [["inter", GEO.voieInter], ["bach", GEO.bachmann], ["his", GEO.his], ["brd", GEO.brDroite], ["brg", GEO.brGauche]].forEach(([k, d]) => {
      voies[k] = el("path", { d, stroke: C.conduction, "stroke-width": 2.2, opacity: 0.35 }, cond);
    });
    const sa = el("ellipse", { cx: 132, cy: 102, rx: 7, ry: 5, fill: C.conduction, stroke: "#8d6e00", "stroke-width": 1 }, cond);
    const nav = el("ellipse", { cx: 181, cy: 178, rx: 6, ry: 4.5, fill: C.conduction, stroke: "#8d6e00", "stroke-width": 1 }, cond);

    // valves : quatre paires de feuillets dont les extrémités sont interpolées
    const feuillet = (parent) => {
      const b = el("path", { fill: "none", stroke: C.valveTrait, "stroke-width": 5, "stroke-linecap": "round" }, parent);
      const h = el("path", { fill: "none", stroke: C.valve, "stroke-width": 2.6, "stroke-linecap": "round" }, parent);
      return [b, h];
    };
    const valves = {
      tricuspide: { g: valvesAV, h1: [122, 184], h2: [174, 184], ferme: [148, 194], ouv1: [130, 220], ouv2: [166, 220], pil1: [140, 226], pil2: [166, 233] },
      mitrale: { g: valvesAV, h1: [244, 177], h2: [302, 174], ferme: [273, 186], ouv1: [252, 212], ouv2: [292, 208], pil1: [250, 244], pil2: [290, 240] },
      aortique: { g: valvesSig, h1: [203, 170], h2: [228, 170], ferme: [215.5, 162], ouv1: [205, 150], ouv2: [226, 150] },
      pulmonaire: { g: valvesSig, h1: [158, 176], h2: [181, 176], ferme: [169.5, 168], ouv1: [161, 156], ouv2: [178, 156] }
    };
    for (const k in valves) {
      const v = valves[k];
      v.f1 = feuillet(v.g); v.f2 = feuillet(v.g);
      if (v.pil1) { v.c1 = el("path", {}, cordages); v.c2 = el("path", {}, cordages); }
    }

    // noms (annotations conservées par défaut)
    const noms = el("g", { class: "noms" }, svg);
    const G = "end", D = "start", xg = 168, xd = 474;
    nom(noms, xg, 14, "veine cave supérieure", [118, -16], G, "#1e3f91");
    nom(noms, xg, 48, "nœud sinusal", [132, 102], G);
    nom(noms, xg, 82, "oreillette droite", [112, 138], G, "#1e3f91");
    nom(noms, xg, 116, "valve pulmonaire", [169, 166], G);
    nom(noms, xg, 150, "nœud auriculo-|ventriculaire", [181, 178], G);
    nom(noms, xg, 196, "valve tricuspide", [148, 196], G);
    nom(noms, xg, 230, "piliers|et cordages", [140, 230], G);
    nom(noms, xg, 276, "ventricule droit|(paroi fine)", [140, 210], G, "#1e3f91");
    nom(noms, xg, 340, "veine cave inférieure", [107, 318], G, "#1e3f91");
    nom(noms, xd, 14, "tronc brachio-céphalique", [238, -14], D, "#7f1010");
    nom(noms, xd, 40, "carotide et sous-|clavière gauches", [282, -16], D, "#7f1010");
    nom(noms, xd, 80, "crosse de l'aorte", [270, 36], D, "#7f1010");
    nom(noms, xd, 106, "tronc pulmonaire", [214, 102], D, "#1e3f91");
    nom(noms, xd, 132, "veines pulmonaires", [356, 120], D, "#7f1010");
    nom(noms, xd, 158, "oreillette gauche", [290, 130], D, "#7f1010");
    nom(noms, xd, 184, "valve aortique", [216, 162], D);
    nom(noms, xd, 210, "valve mitrale", [273, 190], D);
    nom(noms, xd, 236, "faisceau de His|et ses branches", [204, 212], D);
    nom(noms, xd, 276, "septum|interventriculaire", [216, 246], D);
    nom(noms, xd, 316, "ventricule gauche|(paroi épaisse)", [326, 236], D, "#7f1010");
    nom(noms, xd, 358, "pointe du cœur (apex)", [296, 312], D);

    function point(a, b, f) { return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]; }
    function dessinerValve(v, ouverture) {
      const t1 = point(v.ferme, v.ouv1, ouverture), t2 = point(v.ferme, v.ouv2, ouverture);
      const d1 = "M" + v.h1 + " Q" + point(v.h1, t1, 0.5).map((n, i) => n + (i ? 3 : 0)) + " " + t1;
      const d2 = "M" + v.h2 + " Q" + point(v.h2, t2, 0.5).map((n, i) => n + (i ? 3 : 0)) + " " + t2;
      v.f1.forEach((p) => p.setAttribute("d", d1)); v.f2.forEach((p) => p.setAttribute("d", d2));
      if (v.c1) {
        const mou = 7 * ouverture; // le cordage pend quand la valve est ouverte, il est tendu quand elle est fermée
        const c = (a, b) => "M" + a + " Q" + ((a[0] + b[0]) / 2 + mou) + "," + ((a[1] + b[1]) / 2) + " " + b;
        v.c1.setAttribute("d", c(t1, v.pil1)); v.c2.setAttribute("d", c(t2, v.pil2));
      }
    }
    function echelle(g, cx, cy, s) { g.setAttribute("transform", "translate(" + cx + " " + cy + ") scale(" + s + ") translate(" + -cx + " " + -cy + ")"); }

    function majFlux(e, dt) {
      const entree = e.ouvAV > 0.5 ? (0.35 + 1.6 * e.a) : 0, sortie = e.ouvSig > 0.5 ? 1.3 : 0;
      for (const x of flux) {
        if (!x.pts) echantillonner(x);
        const actif = x.f.sens === "in" ? entree : sortie;
        const cible = actif > 0 ? 1 : 0;
        x.op = dt ? x.op + (cible - x.op) * Math.min(1, dt / 0.06) : cible;
        x.decalage = (x.decalage + actif * dt * 260 / x.L) % 1;
        x.fleches.forEach((g, i) => {
          const u = (x.decalage + i / x.fleches.length) % 1, k = u * (x.pts.length - 1), j = Math.min(x.pts.length - 2, Math.floor(k));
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
      cordages.setAttribute("stroke-width", (1.1 + 0.9 * (1 - e.ouvAV) * e.systole).toFixed(2));
      const sv = 1.035 - 0.085 * e.systole - 0.03 * (1 - remplissage);
      echelle(gV, 214, 178, sv);
      echelle(gOD, 136, 178, 1 - 0.09 * e.a);
      echelle(gOG, 276, 172, 1 - 0.09 * e.a);
      dessinerValve(valves.tricuspide, e.ouvAV); dessinerValve(valves.mitrale, e.ouvAV);
      dessinerValve(valves.aortique, e.ouvSig); dessinerValve(valves.pulmonaire, e.ouvSig);
      sa.setAttribute("opacity", 0.45 + 0.55 * e.sa);
      nav.setAttribute("opacity", 0.45 + 0.55 * Math.max(e.nav, e.his));
      voies.inter.setAttribute("opacity", 0.3 + 0.7 * e.sa);
      voies.bach.setAttribute("opacity", 0.3 + 0.7 * e.sa);
      voies.his.setAttribute("opacity", 0.3 + 0.7 * e.his);
      voies.brd.setAttribute("opacity", 0.3 + 0.7 * e.his);
      voies.brg.setAttribute("opacity", 0.3 + 0.7 * e.his);
      const w = 2.2 + 2.5 * e.his;
      voies.his.setAttribute("stroke-width", w); voies.brd.setAttribute("stroke-width", w); voies.brg.setAttribute("stroke-width", w);
      voies.inter.setAttribute("stroke-width", 2.2 + 2.5 * e.sa); voies.bach.setAttribute("stroke-width", 2.2 + 2.5 * e.sa);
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
      '<div class="ry-scene"><svg class="ry-coeur" viewBox="0 0 640 372" role="img" aria-label="Cœur en coupe animé"></svg></div>' +
      '<p class="ry-phase" aria-live="off"></p>' +
      '<label class="ry-option"><input type="checkbox" class="ry-avec-ecg" checked> Afficher l\'ECG synchronisé</label>' +
      '<div class="ry-bloc-ecg"><canvas class="ry-ecg" height="170" aria-label="Électrocardiogramme animé"></canvas>' +
      '<p class="ry-onde"></p></div>' +
      '<div class="ry-jauge"><span>Remplissage du ventricule gauche</span><div class="ry-barre-jauge"><div class="ry-niveau"></div></div></div>' +
      '<div class="ry-legende"><span class="lfb">➜</span> sang pauvre en oxygène <span class="lfr">➜</span> sang riche en oxygène <span class="lp">P</span> oreillettes <span class="lq">QRS</span> ventricules <span class="lt">T</span> repolarisation <span class="lc">jaune</span> conduction électrique</div>' +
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
