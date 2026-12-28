/* Les quatre valves vues d'en haut (oreillettes retirées) : planche Servier Medical Art (CC BY 4.0), déjà utilisée
   dans l'application, posée dans la scène 3D à la place de la coupe du cœur, perpendiculaire à l'axe base-pointe.
   Orientation de la planche : l'avant du patient (valve pulmonaire) en bas, la gauche du patient (mitrale) à droite,
   comme sur le dessin d'origine. */
import * as M from "./moteur3d.js";
const { THREE, V } = M;

export const COUL_GAUCHE = "#b3262b", COUL_DROIT = "#2f5fcf";
const IMG = { src: "../data/pocket/planches/valves.png", l: 420, h: 378 };
// centre de chaque valve sur le dessin, en pixels
const PIX = { tricuspide: [118, 130], mitrale: [278, 140], valve_ao: [173, 234], valve_p: [210, 312] };

export function schemaValves(m, centre, axe, largeur = 11) {
  const n = axe.clone().normalize(), e1 = V(0, 0, 1).addScaledVector(n, -n.z).normalize();   // e1 : vers l'avant du patient
  const X = n.clone().cross(e1).normalize(), Y = e1.clone().negate();                          // X : droite de l'écran, Y : haut de l'écran (arrière)
  const Wd = largeur, Ht = largeur * IMG.h / IMG.l;
  const tex = new THREE.TextureLoader().load(IMG.src); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthTest: false, depthWrite: false, toneMapped: false });
  const me = new THREE.Mesh(new THREE.PlaneGeometry(Wd, Ht), mat); me.visible = false;
  me.matrixAutoUpdate = false; me.matrix.makeBasis(X, Y, n).setPosition(centre); me.matrixWorldNeedsUpdate = true;
  m.scene.add(me);
  const pos = {}; for (const k in PIX) { const [px, py] = PIX[k]; pos[k] = centre.clone().addScaledVector(X, (px / IMG.l - 0.5) * Wd).addScaledVector(Y, (0.5 - py / IMG.h) * Ht); }
  me.renderOrder = -1;   // dessinée en premier : la valve aortique 3D se pose dessus
  return { groupe: me, pos, haut: Y, X, n, rAo: 41 / IMG.l * Wd, opacite(o) { me.visible = o > 0.01; mat.opacity = o; } };
}

/* Les états de la valve aortique posés sur la planche, dans le style Servier : chaque état est une pastille ronde
   découpée dans les planches de l'application (valve calcifiée, valve mécanique, valve biologique) ou dessinée
   (anneau vide après retrait des sigmoïdes). */
const ETATS = {
  calc: { src: "../data/pocket/planches/valve-calcifiee.png", cx: 112, cy: 108, r: 104 },
  meca: { src: "../data/pocket/planches/valves-protheses.png", cx: 278, cy: 141, r: 55 },
  bio: { src: "../data/pocket/planches/valves-protheses.png", cx: 194, cy: 313, r: 37 },
};
export function etatsAortique(m, S) {
  const r = S.rAo * 1.18, out = {};
  const plaque = (dessin) => {
    const c = document.createElement("canvas"); c.width = c.height = 256; const x = c.getContext("2d");
    x.save(); x.beginPath(); x.arc(128, 128, 126, 0, 7); x.clip(); dessin(x); x.restore();
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
    const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthTest: false, depthWrite: false, toneMapped: false });
    const me = new THREE.Mesh(new THREE.PlaneGeometry(2 * r, 2 * r), mat); me.renderOrder = 5; me.visible = false;
    me.matrixAutoUpdate = false; me.matrix.makeBasis(S.X, S.haut, S.n).setPosition(S.pos.valve_ao.clone().addScaledVector(S.n, 0.03)); me.matrixWorldNeedsUpdate = true;
    m.scene.add(me); return { me, mat, tex };
  };
  for (const k in ETATS) {
    const e = ETATS[k], img = new Image();
    const p = plaque(() => {}); out[k] = p;
    img.onload = () => { const x = p.tex.image.getContext("2d"); x.save(); x.beginPath(); x.arc(128, 128, 126, 0, 7); x.clip();
      x.fillStyle = "#8e1d26"; x.fillRect(0, 0, 256, 256); x.drawImage(img, e.cx - e.r, e.cy - e.r, 2 * e.r, 2 * e.r, 0, 0, 256, 256); x.restore(); p.tex.needsUpdate = true; };
    img.src = e.src;
  }
  // anneau vide : orifice rouge sombre (vers le ventricule gauche) dans un anneau blanc, sigmoïdes retirées
  out.vide = plaque((x) => {
    x.fillStyle = "#f4dcd6"; x.fillRect(0, 0, 256, 256);
    x.beginPath(); x.arc(128, 128, 112, 0, 7); x.fillStyle = "#f6f1ea"; x.fill(); x.lineWidth = 5; x.strokeStyle = "#5a2a2a"; x.stroke();
    const g = x.createRadialGradient(128, 128, 10, 128, 128, 96); g.addColorStop(0, "#3a070c"); g.addColorStop(1, "#8e1d26");
    x.beginPath(); x.arc(128, 128, 94, 0, 7); x.fillStyle = g; x.fill(); x.lineWidth = 4; x.strokeStyle = "#5a2a2a"; x.stroke();
  });
  return { regler(o) { for (const k in out) { const v = o[k] || 0; out[k].mat.opacity = v; out[k].me.visible = v > 0.01; } } };
}

/* Valve aortique animée, dessinée image par image dans le style de la planche (vue d'en haut) :
   sigmoïdes rouges qui s'ouvrent (orifice en triangle) et se ferment (Y), calcaire, anneau vide,
   valve mécanique à deux ailettes, valve biologique (feuillets clairs, montants, collerette cousue). */
export function valveAortiqueAnimee(m, S) {
  const r = S.rAo * 1.2, c = document.createElement("canvas"); c.width = c.height = 320; const x = c.getContext("2d");
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthTest: false, depthWrite: false, toneMapped: false });
  const me = new THREE.Mesh(new THREE.PlaneGeometry(2 * r, 2 * r), mat); me.renderOrder = 5; me.visible = false;
  me.matrixAutoUpdate = false; me.matrix.makeBasis(S.X, S.haut, S.n).setPosition(S.pos.valve_ao.clone().addScaledVector(S.n, 0.03)); me.matrixWorldNeedsUpdate = true;
  m.scene.add(me);
  const C = 160, RI = 112, TRAIT = "#4a2328";
  const dir = (a, k) => [C + Math.cos(a) * k, C + Math.sin(a) * k];
  const COM = [-Math.PI / 2, Math.PI / 6, 5 * Math.PI / 6];   // commissures (bouts du Y)
  const nodules = Array.from({ length: 14 }, (_, i) => ({ a: i * 2.39, k: 0.35 + 0.5 * ((i * 0.618) % 1), s: 7 + (i % 4) * 2.5 }));
  const anneau = (coul, larg) => { x.beginPath(); x.arc(C, C, RI + larg / 2, 0, 7); x.lineWidth = larg; x.strokeStyle = coul; x.stroke();
    x.lineWidth = 3; x.strokeStyle = TRAIT; x.beginPath(); x.arc(C, C, RI + larg, 0, 7); x.stroke(); x.beginPath(); x.arc(C, C, RI, 0, 7); x.stroke(); };
  // sigmoïdes : o = ouverture 0..1 ; couleurs du tissu
  function sigmoides(o, ca, cb, bord) {
    const g = x.createRadialGradient(C - 25, C - 30, 10, C, C, RI); g.addColorStop(0, ca); g.addColorStop(1, cb);
    x.beginPath(); x.arc(C, C, RI, 0, 7); x.fillStyle = g; x.fill();
    const rr = o * 0.78 * RI, V = COM.map((a) => dir(a, rr));
    if (rr > 1) { // orifice : triangle aux côtés bombés
      x.beginPath(); x.moveTo(...V[0]);
      for (let k = 0; k < 3; k++) { const a = (COM[k] + COM[(k + 1) % 3] + (k === 2 ? 2 * Math.PI : 0)) / 2, q = dir(a, rr * 0.62), p = V[(k + 1) % 3]; x.quadraticCurveTo(q[0], q[1], p[0], p[1]); }
      const gh = x.createRadialGradient(C, C, 2, C, C, rr); gh.addColorStop(0, "#1c0306"); gh.addColorStop(1, "#5b0d14"); x.fillStyle = gh; x.fill();
      x.lineWidth = 6; x.strokeStyle = bord; x.stroke(); x.lineWidth = 2; x.strokeStyle = TRAIT; x.stroke();
    }
    for (let k = 0; k < 3; k++) { const e = dir(COM[k], RI); x.beginPath(); x.moveTo(...V[k]); x.lineTo(...e); x.lineWidth = 9; x.strokeStyle = TRAIT; x.stroke(); x.lineWidth = 5; x.strokeStyle = bord; x.stroke(); }
    if (rr <= 1) { x.beginPath(); x.arc(C, C, 6, 0, 7); x.fillStyle = bord; x.fill(); }
  }
  function mecanique(o) {
    x.beginPath(); x.arc(C, C, RI, 0, 7); x.fillStyle = "#2a0609"; x.fill();
    const w = Math.max(0.12, Math.cos(o * 1.35));   // ailettes vues de face (fermées) puis de champ (ouvertes)
    for (const s of [-1, 1]) { x.save(); x.beginPath(); x.arc(C, C, RI - 4, 0, 7); x.clip();
      x.translate(C + s * RI * 0.5 * (1 - w) * 0.0, C); x.beginPath(); x.ellipse(s * RI * 0.5 * w, 0, RI * 0.5 * w, RI - 6, 0, 0, 7);
      const g = x.createLinearGradient(-RI, 0, RI, 0); g.addColorStop(0, "#6c6f78"); g.addColorStop(0.5, "#a9adb6"); g.addColorStop(1, "#5c5f68");
      x.fillStyle = g; x.fill(); x.lineWidth = 3; x.strokeStyle = "#2c2e35"; x.stroke(); x.restore(); }
    x.beginPath(); x.moveTo(C, C - RI + 4); x.lineTo(C, C + RI - 4); x.lineWidth = 3; x.strokeStyle = "#2c2e35"; x.stroke();
    anneau("#c9ccd3", 14);
  }
  function sutures() { for (let i = 0; i < 18; i++) { const a = i / 18 * 2 * Math.PI, p = dir(a, RI + 18); x.beginPath(); x.arc(p[0], p[1], 4, 0, 7); x.fillStyle = "#2747b8"; x.fill(); } }
  return {
    dessiner(E) {
      x.clearRect(0, 0, 320, 320);
      const nat = 1 - E.vide - E.meca - E.bio;
      if (nat > 0.01) { x.globalAlpha = nat;
        const k = E.calc, mixc = (a, b) => "#" + [0, 2, 4].map((i) => Math.round(parseInt(a.substr(i + 1, 2), 16) * (1 - k) + parseInt(b.substr(i + 1, 2), 16) * k).toString(16).padStart(2, "0")).join("");
        const fu = E.fuite || 0, oN = Math.max(E.ouv * (1 - 0.72 * k), 0.42 * fu);   // insuffisance : les sigmoïdes ne se rejoignent plus
        sigmoides(oN, mixc("#f06a4f", "#ead7a0"), mixc("#c4241f", "#b98a4a"), mixc("#b9bec6", "#f4ecd2"));
        if (fu > 0.01 && E.ouv < 0.5) {   // diastole : le sang reflue par le trou central (jet rouge vif + ondes qui s'enfoncent vers le ventricule)
          const j = fu * (1 - E.ouv / 0.5), R = 0.42 * 0.78 * RI;
          x.globalAlpha = nat;
          const g = x.createRadialGradient(C, C, 2, C, C, R * 1.25); g.addColorStop(0, `rgba(255,60,45,${j})`); g.addColorStop(0.6, `rgba(255,60,45,${0.7 * j})`); g.addColorStop(1, "rgba(255,60,45,0)");
          x.beginPath(); x.arc(C, C, R * 1.25, 0, 7); x.fillStyle = g; x.fill();
          for (let q = 0; q < 3; q++) { const f = ((E.h || 0) * 2.2 + q / 3) % 1;   // anneaux qui rétrécissent : le sang s'en va vers le bas
            x.beginPath(); x.arc(C, C, R * (1.1 - 0.9 * f), 0, 7); x.lineWidth = 4; x.strokeStyle = `rgba(255,235,225,${j * (1 - f)})`; x.stroke(); }
        }
        if (k > 0.01) { x.globalAlpha = nat * k; for (const n of nodules) { const p = dir(n.a, n.k * RI); x.beginPath(); x.arc(p[0], p[1], n.s, 0, 7); x.fillStyle = "#fbf6e2"; x.fill(); x.lineWidth = 2; x.strokeStyle = "#9b8350"; x.stroke(); } x.globalAlpha = nat; }
        anneau("#f3e9e2", 12); }
      if (E.vide > 0.01) { x.globalAlpha = E.vide; x.beginPath(); x.arc(C, C, RI, 0, 7); const g = x.createRadialGradient(C, C, 10, C, C, RI); g.addColorStop(0, "#2a0509"); g.addColorStop(1, "#8e1d26"); x.fillStyle = g; x.fill(); anneau("#f6f1ea", 12); }
      if (E.meca > 0.01) { x.globalAlpha = E.meca; mecanique(E.ouv); sutures(); }
      if (E.bio > 0.01) { x.globalAlpha = E.bio; sigmoides(E.ouv, "#fbf1dc", "#dcc49a", "#b59a6c");
        for (const a of COM) { const p = dir(a, RI + 4); x.beginPath(); x.arc(p[0], p[1], 9, 0, 7); x.fillStyle = "#f7f3ec"; x.fill(); x.lineWidth = 3; x.strokeStyle = TRAIT; x.stroke(); }
        anneau("#f7f3ec", 16); sutures(); }
      x.globalAlpha = 1; tex.needsUpdate = true;
    },
    regler(o) { mat.opacity = o; me.visible = o > 0.01; },
  };
}
