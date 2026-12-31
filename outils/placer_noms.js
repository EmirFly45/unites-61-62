/* Outil de travail (pas chargé par l'application) : trouve pour chaque nom d'une maquette 3D
   une place au bord gauche ou droit de l'image qui ne cache pas l'anatomie ni les instruments.
   Dans la console d'une page maquette ouverte au format téléphone (430 x 860) :
     const { placer } = await import("../outils/placer_noms.js"); const r = await placer(); r.texte
   r.texte est la ligne « bords: [...] » à mettre dans les options de creer().
   Méthode : à plusieurs instants où le nom est affiché, l'image est lue pixel par pixel ;
   un pixel compte comme « anatomie » s'il est coloré (vaisseau, organe, fil bleu) ou sombre (instrument).
   Pour chaque nom, on garde la colonne et la hauteur qui recouvrent le moins d'anatomie,
   sans chevaucher un nom affiché en même temps. */
// libre: false : seulement les bords gauche et droit (jamais une place au milieu de l'image)
export async function placer({ pasY = 6, echantillons = 6, libre = true } = {}) {
  return placerUne({ pasY, echantillons, libre });
}
// essaie plusieurs reculs de caméra et garde le plus petit qui laisse les bords libres (anatomie cachée ≤ seuil)
export async function placerAvecRecul({ reculs = [1, 1.15, 1.3], seuil = 0.01 } = {}) {
  let r;
  for (const k of reculs) { window.maquette.recul(k); r = await placerUne({}); r.recul = k; if (r.pire <= seuil) break; }
  r.texte = (r.recul > 1 ? `recul: ${r.recul}, ` : "") + r.texte; return r;
}
async function placerUne({ pasY = 6, echantillons = 6, libre = true } = {}) {
  const mq = window.maquette, m = mq.m, cadre = m.cadre || m.renderer.domElement.parentElement;
  cadre.classList.add("bords");
  const W = cadre.clientWidth, H = cadre.clientHeight, can = m.renderer.domElement;
  const tmp = document.createElement("canvas"); tmp.width = W; tmp.height = H; const cx = tmp.getContext("2d", { willReadFrequently: true });
  const ph = document.getElementById("phase"), yHaut = Math.max(140, ph ? ph.offsetTop + ph.offsetHeight + 24 : 140);
  const dort = (ms) => new Promise((r) => setTimeout(r, ms));
  // carte d'importance (somme cumulée 2D pour lire vite la moyenne d'un rectangle)
  // silhouette de l'anatomie et des instruments : tout ce qui est rendu, sauf la peau et les enveloppes presque transparentes
  const blanc = new m.THREE.MeshBasicMaterial({ color: 0xffffff });
  // m.fond(t) : décor qu'un nom peut recouvrir à cet instant (ex. paroi rose vue dans l'endoscope)
  function carte(t) {
    const caches = [];
    for (const o of (m.fond ? m.fond(t) : [])) if (o && o.visible) { o.visible = false; caches.push(o); }
    m.scene.traverse((o) => { if ((o.isMesh || o.isLine || o.isPoints) && o.visible) { const mt = o.material; if (o.name === "peau" || (mt && mt.visible === false) || (m.generique && mt && mt.isShaderMaterial && mt.transparent) || (mt && mt.transparent && mt.opacity < (m.generique ? 0.25 : 0.2) && !mt.isShaderMaterial)) { o.visible = false; caches.push(o); } } });
    const avant = m.scene.overrideMaterial, fond = m.scene.background; m.scene.overrideMaterial = blanc; m.scene.background = null;
    m.renderer.setClearColor(0x000000, 0); m.renderer.render(m.scene, m.camera);
    cx.clearRect(0, 0, W, H); cx.drawImage(can, 0, 0, W, H);
    m.scene.overrideMaterial = avant; m.scene.background = fond; caches.forEach((o) => { o.visible = true; });
    const d = cx.getImageData(0, 0, W, H).data, S = new Float32Array((W + 1) * (H + 1));
    for (let y = 0; y < H; y++) { let ligne = 0;
      for (let x = 0; x < W; x++) { ligne += d[(y * W + x) * 4 + 3] > 40 ? 1 : 0; S[(y + 1) * (W + 1) + x + 1] = S[y * (W + 1) + x + 1] + ligne; } }
    // la petite vue d'ensemble (vignette) compte comme de l'anatomie
    const vg = cadre.querySelector(".vignette, #mini");
    return { S, vg: vg && vg.style.display !== "none" && vg.style.opacity !== "0" ? vg.getBoundingClientRect() : null, box: cadre.getBoundingClientRect() };
  }
  const moy = (c, x0, y0, x1, y1) => { x0 = Math.max(0, Math.round(x0)); y0 = Math.max(0, Math.round(y0)); x1 = Math.min(W, Math.round(x1)); y1 = Math.min(H, Math.round(y1));
    if (x1 <= x0 || y1 <= y0) return 1; const S = c.S, L = W + 1;
    let s = (S[y1 * L + x1] - S[y0 * L + x1] - S[y1 * L + x0] + S[y0 * L + x0]) / ((x1 - x0) * (y1 - y0));
    if (c.vg) { const v = c.vg, vx0 = v.left - c.box.left, vy0 = v.top - c.box.top; if (x0 < vx0 + v.width && x1 > vx0 && y0 < vy0 + v.height && y1 > vy0) s += 1; }
    return s; };
  const liste = m.ETIQ.map((x, i) => ({ x, i })).filter(({ x }) => !x.ecran && !x.place);
  const DUREE = m.DUREE || Math.max(...m.ETIQ.map((x) => x.a)) || 60;
  // pages qui ne passent pas par le moteur : on regarde à quels instants chaque nom est vraiment affiché
  const vus = m.ETIQ.map(() => []);
  if (m.generique) {
    for (let t = 0.1; t < DUREE; t += 0.25) { mq.aller(t); mq.pas(); m.ETIQ.forEach((x, i) => { if (x.d.style.opacity === "1") vus[i].push(t); }); }
  }
  const sst = document.getElementById("soustitre"), yBas = sst && cadre.contains(sst) && sst.offsetHeight ? Math.min(H * 0.9, sst.getBoundingClientRect().top - cadre.getBoundingClientRect().top - 8) : H * 0.9;
  const res = m.ETIQ.map(() => null), poses = [];
  const DE = (o) => (m.generique ? (vus[o.i][0] ?? 1e9) : o.x.de), FIN = (i, x) => (m.generique ? (vus[i].length ? vus[i][vus[i].length - 1] + 0.25 : 0) : x.a);
  liste.sort((a, b) => DE(a) - DE(b));
  for (const { x, i } of liste) {
    const de0 = DE({ x, i }), a0 = FIN(i, x);
    let ts;
    if (m.generique) { const v = vus[i]; ts = Array.from({ length: Math.min(echantillons, v.length) }, (_, k) => v[Math.floor((k + 0.5) * v.length / Math.min(echantillons, v.length))]); }
    else { const de = Math.max(0, x.de + 0.25), a = Math.min(x.a - 0.1, DUREE - 0.05); if (a <= de) continue;
      ts = Array.from({ length: echantillons }, (_, k) => de + (a - de) * (k + 0.5) / echantillons).filter((t) => !x.si || x.si(t)); }
    if (!ts.length) continue;
    const w = x.d.offsetWidth + 4, h = x.d.offsetHeight + 4;
    // places essayées : colonne gauche, colonne droite, puis n'importe où dans l'image (bandes libres en haut, en bas, entre deux organes)
    const cand = [];
    for (let y = yHaut + h / 2; y <= yBas - h / 2; y += pasY) {
      cand.push({ cote: "g", x: 6 + w / 2, y }, { cote: "d", x: W - 6 - w / 2, y });
      if (libre) for (let xc = 6 + w / 2 + 16; xc < W - 6 - w / 2 - 8; xc += 16) cand.push({ cote: "p", x: xc, y });
    }
    const cout = new Float32Array(cand.length), ancres = [];
    for (const t of ts) {
      mq.aller(t); mq.pas(); await dort(30); mq.pas();
      const c = carte(t);
      if (m.generique) { if (!x.ancre) continue; ancres.push(x.ancre.slice()); }
      else { const p = x.pt(t); if (!p) continue; const v = p.clone().project(m.camera); ancres.push([(v.x + 1) / 2 * W, (1 - v.y) / 2 * H]); }
      cand.forEach((q, k) => { cout[k] += moy(c, q.x - w / 2, q.y - h / 2, q.x + w / 2, q.y + h / 2); });
    }
    if (!ancres.length) continue;
    const AX = ancres.reduce((s, q) => s + q[0], 0) / ancres.length, AY = ancres.reduce((s, q) => s + q[1], 0) / ancres.length;
    let best = null;
    cand.forEach((q, k) => {
      const gene = poses.some((o) => o.de < a0 && de0 < o.a && Math.abs(o.x - q.x) < (o.w + w) / 2 + 6 && Math.abs(o.y - q.y) < (o.h + h) / 2 + 6);
      if (gene) return;
      const ana = cout[k] / ancres.length, dist = Math.hypot(q.x - AX, q.y - AY);
      // d'abord ne rien cacher ; ensuite préférer les bords ; puis rester près du point nommé (mais pas dessus : le trait doit se voir)
      const c = 6 * ana + (ana > 0.002 ? 0.05 : 0) + (q.cote === "p" ? 0.02 : 0) + ((q.cote === "g") !== (AX < W / 2) && q.cote !== "p" ? 0.25 : 0) + 0.0004 * Math.abs(q.y - AY) + (dist < 40 ? 0.05 : 0);
      if (!best || c < best.c) best = { c, ...q, ana };
    });
    if (!best) continue;
    poses.push({ x: best.x, y: best.y, w, h, de: de0, a: a0 });
    res[i] = best.cote === "p" ? ["p", +(best.x / W).toFixed(3), +(best.y / H).toFixed(3), +best.ana.toFixed(3)] : [best.cote, +(best.y / H).toFixed(3), +best.ana.toFixed(3)];
  }
  const pire = Math.max(0, ...res.filter(Boolean).map((r) => r[r.length - 1]));
  const texte = (m.generique ? "BORDS = [" : "bords: [") + res.map((r) => (!r ? "null" : r[0] === "p" ? `["p", ${r[1]}, ${r[2]}]` : `["${r[0]}", ${r[1]}]`)).join(", ") + "]";
  const rapport = res.map((r, i) => `${i} ${m.ETIQ[i].d.textContent} → ${r ? r.join(" ") : "(fixe)"}`).join("\n");
  return { res, texte, rapport, pire };
}
