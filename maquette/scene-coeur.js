/* Cœur en 3D (BodyParts3D) : les quatre cavités, les quatre valves, les coronaires, l'aorte, le tronc pulmonaire,
   les veines caves et pulmonaires, l'artère thoracique interne gauche, le sternum, les côtes et la peau en verre.
   Sert à l'anatomie du cœur, au pontage coronarien, aux valves (Ross…), à la greffe et à l'assistance ventriculaire. */
import * as M from "./moteur3d.js";
const { THREE, V, clamp, lisse } = M;

export const COUL = { muscle: "#a2343b", droit: "#3f5fc4", gauche: "#d23a30", valve: "#efe2cb" };
const myocarde = () => M.muscle(new THREE.MeshPhysicalMaterial({ color: COUL.muscle, transparent: true, roughness: 0.45, clearcoat: 0.55, clearcoatRoughness: 0.35, sheen: 0.4, sheenColor: "#ffb3b3" }));
const valve = () => M.coupable(new THREE.MeshPhysicalMaterial({ color: COUL.valve, roughness: 0.5, sheen: 0.6, sheenColor: "#ffffff", clearcoat: 0.4, side: THREE.DoubleSide, transparent: true }));
export const CAV = ["cav_od", "cav_vd", "cav_og", "cav_vg"], VALVES = ["valve_ao", "valve_p", "mitrale", "tricuspide"], COR = ["iva", "cx", "cd"];
export const VAIS = ["aorte", "tronc_p", "vcs", "vci", "vp"];

export function coeur(m) {
  const MAT = {
    peau: M.peauVerre(), sternum: M.os({ couleur: "#d6cfbf", opacite: 0.42 }), cotes: M.os({ couleur: "#d6cfbf", opacite: 0.26 }),
    aorte: M.artere("#d23a30"), tronc_p: M.artere(COUL.droit, { emissive: "#0b1236" }), vcs: M.artere(COUL.droit, { emissive: "#0b1236" }),
    vci: M.artere(COUL.droit, { emissive: "#0b1236" }), vp: M.artere("#d23a30"),
    iva: M.artere("#d8332a"), cx: M.artere("#d8332a"), cd: M.artere("#d8332a"), mammaire_g: M.artere("#d8332a"),
  };
  CAV.forEach((k) => (MAT[k] = myocarde())); VALVES.forEach((k) => (MAT[k] = valve()));
  const ordre = { sternum: 6, cotes: 6, peau: 7 };   // os en verre peints après le cœur (sinon le cœur les recouvre)
  CAV.forEach((k) => (ordre[k] = 2)); VALVES.forEach((k) => (ordre[k] = 3));
  [...VAIS, ...COR, "mammaire_g"].forEach((k) => (ordre[k] = 3)); COR.forEach((k) => (ordre[k] = 4));
  const H = { MAT, m };
  H.R = (nom) => V(...m.INFO.reperes[nom].centre);
  H.boite = (nom) => ({ min: V(...m.INFO.reperes[nom].min), max: V(...m.INFO.reperes[nom].max) });
  H.charger = () => m.charger("../modeles3d/coeur", MAT, ordre).then(() => {
    const P = m.pieces;
    // deux groupes qui battent : les oreillettes, puis les ventricules (avec les coronaires posées dessus)
    const groupe = (noms, centre) => { const g = new THREE.Group(); g.userData.c = centre; m.scene.add(g); noms.forEach((n) => g.add(P[n])); return g; };
    H.gO = groupe(["cav_od", "cav_og"], H.R("cav_od").lerp(H.R("cav_og"), 0.5));
    H.gV = groupe(["cav_vd", "cav_vg", ...COR], H.R("cav_vd").lerp(H.R("cav_vg"), 0.5).add(V(0, -1, 0)));
    H.C = H.R("coeur");
    // pointe du ventricule gauche (point le plus bas de la cavité)
    const p = P.cav_vg.geometry.attributes.position; let k = 0; for (let i = 0; i < p.count; i++) if (p.getY(i) - 0.3 * p.getX(i) < p.getY(k) - 0.3 * p.getX(k)) k = i;
    H.pointe = V(p.getX(k), p.getY(k), p.getZ(k));
  });
  // battement : les oreillettes se contractent, puis les deux ventricules ensemble, puis tout se relâche
  H.phase = 0;
  H.battre = (h, force = 1, freq = 1.05) => {
    const ph = (h * freq) % 1; H.phase = ph;
    const o = force * Math.sin(Math.PI * clamp(ph / 0.16)) * 0.045, v = force * Math.sin(Math.PI * clamp((ph - 0.2) / 0.32)) * 0.055;
    for (const [g, c] of [[H.gO, o], [H.gV, v]]) { const s = 1 - c; g.scale.setScalar(s); g.position.copy(g.userData.c).multiplyScalar(1 - s); }
    return { oreillettes: o / 0.045, ventricules: v / 0.055 };
  };
  H.sang = (h) => { for (const k of [...VAIS, ...COR, "mammaire_g"]) MAT[k].userData.u.tps.value = h; };
  // territoires des coronaires peints sur le muscle (0 = IVA jaune, 1 = circonflexe vert, 2 = coronaire droite bleu)
  H.territoires = () => {
    const T = { mats: [], cols: [], base: [new THREE.Color("#ffd23a"), new THREE.Color("#35c46a"), new THREE.Color("#3a7bff")] };
    for (const n of CAV) {
      const g = m.pieces[n].geometry, te = g.attributes.terr; if (!te) continue;
      const c = new Float32Array(te.count * 3); g.setAttribute("color", new THREE.BufferAttribute(c, 3));
      const mat = new THREE.MeshLambertMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      const me = new THREE.Mesh(g, mat); me.renderOrder = 3; m.pieces[n].add(me); T.mats.push(mat); T.cols.push([g, te, c]);
    }
    const gris = new THREE.Color("#6d6670"), cc = new THREE.Color();
    T.regler = (op, pale = [0, 0, 0]) => {
      T.mats.forEach((mt) => { mt.opacity = op; mt.visible = op > 0.01; });
      for (const [g, te, c] of T.cols) { for (let i = 0; i < te.count; i++) { const t = Math.round(te.getX(i)); cc.copy(T.base[t]).lerp(gris, pale[t]); c[i * 3] = cc.r; c[i * 3 + 1] = cc.g; c[i * 3 + 2] = cc.b; } g.attributes.color.needsUpdate = true; }
    };
    let cle = ""; T.maj = (op, pale) => { const k = op.toFixed(3) + pale.map((x) => x.toFixed(3)).join(); if (k !== cle) { cle = k; T.regler(op, pale); } };
    return T;
  };
  return H;
}
