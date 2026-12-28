/* Les quatre valves vues d'en haut (oreillettes retirées) : planche Servier Medical Art (CC BY 4.0), déjà utilisée
   dans l'application, posée dans la scène 3D à la place de la coupe du cœur, perpendiculaire à l'axe base-pointe.
   Orientation de la planche : l'avant du patient (valve pulmonaire) en bas, la gauche du patient (mitrale) à droite,
   comme sur le dessin d'origine. */
import * as M from "./moteur3d.js";
const { THREE, V } = M;

export const COUL_GAUCHE = "#b3262b", COUL_DROIT = "#2f5fcf";
const IMG = { src: "../data/pocket/planches/valves.png", l: 420, h: 378 };
// centre de chaque valve sur le dessin, en pixels
const PIX = { tricuspide: [118, 130], mitrale: [278, 140], valve_ao: [184, 226], valve_p: [210, 312] };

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
  return { groupe: me, pos, haut: Y, X, n, rAo: 36 / IMG.l * Wd, opacite(o) { me.visible = o > 0.01; mat.opacity = o; } };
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
