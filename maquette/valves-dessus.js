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
  const me = new THREE.Mesh(new THREE.PlaneGeometry(Wd, Ht), mat); me.renderOrder = 20; me.visible = false;
  me.matrixAutoUpdate = false; me.matrix.makeBasis(X, Y, n).setPosition(centre); me.matrixWorldNeedsUpdate = true;
  m.scene.add(me);
  const pos = {}; for (const k in PIX) { const [px, py] = PIX[k]; pos[k] = centre.clone().addScaledVector(X, (px / IMG.l - 0.5) * Wd).addScaledVector(Y, (0.5 - py / IMG.h) * Ht); }
  return { groupe: me, pos, haut: Y, opacite(o) { me.visible = o > 0.01; mat.opacity = o; } };
}
