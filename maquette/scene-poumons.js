/* Poumons en 3D : les cinq lobes (reconstruits autour de l'arbre bronchique de BodyParts3D), la trachée et les bronches,
   le cœur, le diaphragme, les côtes et la peau en verre. Sert à la lobectomie, la segmentectomie, la pneumectomie,
   la résection en coin (wedge) et au talcage. */
import * as M from "./moteur3d.js";
const { THREE, V, clamp } = M;

export const LOBES = ["lsd", "lmd", "lid", "lsg", "lig"];
export const DROIT = ["lsd", "lmd", "lid"], GAUCHE = ["lsg", "lig"];
export const COUL_LOBE = { lsd: "#e58f8f", lmd: "#8fcf88", lid: "#86a9e3", lsg: "#e6c47e", lig: "#b39ae0" };
export const ROSE = "#e9a2a0";
const tissu = (c) => M.muscle(new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.62, sheen: 0.6, sheenColor: new THREE.Color("#ffe1e1"), clearcoat: 0.25, transparent: true, side: THREE.DoubleSide }), 2.6);

export function poumons(m) {
  const MAT = {
    peau: M.peauVerre(), cotes: M.os({ couleur: "#d6cfbf", opacite: 0.3 }),
    diaphragme: M.muscle(new THREE.MeshPhysicalMaterial({ color: "#b0544a", roughness: 0.55, transparent: true, opacity: 0.35, depthWrite: false })),
    coeur: M.muscle(new THREE.MeshPhysicalMaterial({ color: "#b4343a", roughness: 0.45, clearcoat: 0.5 })),
    trachee: new THREE.MeshPhysicalMaterial({ color: "#eee6d8", roughness: 0.5, clearcoat: 0.3 }),
  };
  MAT.bronches = MAT.trachee;
  LOBES.forEach((k) => { MAT[k] = tissu(ROSE); MAT["br_" + k] = new THREE.MeshPhysicalMaterial({ color: "#f3ecdf", roughness: 0.5, clearcoat: 0.3, transparent: true }); });
  const ordre = { peau: 7, cotes: 6, diaphragme: 5 }; LOBES.forEach((k) => (ordre[k] = 3)); LOBES.forEach((k) => (ordre["br_" + k] = 2));
  const L = { MAT, m };
  L.R = (nom) => V(...m.INFO.reperes[nom].centre);
  L.charger = () => m.charger("../modeles3d/poumons", MAT, ordre).then(() => {
    const P = m.pieces;
    // chaque lobe et sa bronche dans un groupe (on peut le retirer) ; chaque poumon dans un groupe (il respire)
    L.gD = new THREE.Group(); L.gG = new THREE.Group(); m.scene.add(L.gD, L.gG);
    L.gD.userData.c = L.R("bronche_d"); L.gG.userData.c = L.R("bronche_g");
    L.g = {};
    for (const k of LOBES) { const g = new THREE.Group(); g.add(P[k], P["br_" + k]); (DROIT.includes(k) ? L.gD : L.gG).add(g); L.g[k] = g; }
  });
  // respiration : les poumons gonflent un peu autour du hile
  L.respirer = (h, ampl = 1, freq = 0.28) => {
    const s = 1 + 0.025 * ampl * (0.5 - 0.5 * Math.cos(2 * Math.PI * h * freq));
    for (const g of [L.gD, L.gG]) { g.scale.setScalar(s); g.position.copy(g.userData.c).multiplyScalar(1 - s); }
    return s;
  };
  // couleur des lobes : 0 = tous roses, 1 = chaque lobe dans sa couleur
  L.couleurs = (f, sauf = []) => { const c = new THREE.Color(); for (const k of LOBES) if (!sauf.includes(k)) MAT[k].color.copy(c.set(ROSE).lerp(new THREE.Color(COUL_LOBE[k]), clamp(f))); };
  L.opacite = (k, o) => { M.verre(MAT[k], o); };
  // couper une surface en deux : les triangles retenus par « garder(i) » (indice de sommet) forment la pièce retirée
  L.decouper = (nom, garder) => {
    const src = m.pieces[nom], g = src.geometry, idx = g.index.array, A = [], B = [];
    for (let t = 0; t < idx.length; t += 3) { const n = garder(idx[t]) + garder(idx[t + 1]) + garder(idx[t + 2]); (n >= 2 ? A : B).push(idx[t], idx[t + 1], idx[t + 2]); }
    const fab = (I) => { const ng = new THREE.BufferGeometry(); for (const a in g.attributes) ng.setAttribute(a, g.attributes[a]); ng.setIndex(I); return ng; };
    // bord de la pièce (arêtes qui n'appartiennent qu'à un triangle de la pièce)
    const cpt = new Map(); for (let t = 0; t < A.length; t += 3) for (const [a, b] of [[A[t], A[t + 1]], [A[t + 1], A[t + 2]], [A[t + 2], A[t]]]) { const k = a < b ? a + "," + b : b + "," + a; cpt.set(k, (cpt.get(k) || 0) + 1); }
    const p = g.attributes.position, bord = [];
    for (const [k, n] of cpt) if (n === 1) { const [a] = k.split(",").map(Number); bord.push(V(p.getX(a), p.getY(a), p.getZ(a))); }
    const piece = new THREE.Mesh(fab(A), src.material.clone()); const reste = new THREE.Mesh(fab(B), src.material);
    piece.renderOrder = reste.renderOrder = src.renderOrder; src.parent.add(piece, reste); src.visible = false;
    return { piece, reste, bord };
  };
  // agrafes posées le long d'une ligne de points
  L.agrafes = (pts, n = 24, taille = 0.35) => {
    const gr = new THREE.Group(), mat = new THREE.MeshPhysicalMaterial({ color: "#c9d0d8", metalness: 1, roughness: 0.25 });
    const geo = new THREE.TorusGeometry(taille, taille * 0.18, 5, 10, Math.PI);
    const pas = Math.max(1, Math.floor(pts.length / n));
    for (let i = 0; i < pts.length; i += pas) { const a = new THREE.Mesh(geo, mat); a.position.copy(pts[i]); a.rotation.set(Math.random() * 3, Math.random() * 3, 0); a.renderOrder = 8; gr.add(a); }
    return gr;
  };
  // une tumeur (masse grisâtre bosselée)
  L.tumeur = (rayon = 1.2) => {
    const geo = new THREE.IcosahedronGeometry(rayon, 4), p = geo.attributes.position, v = V(0, 0, 0);
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const f = 1 + 0.18 * Math.sin(v.x * 4.1) * Math.sin(v.y * 3.7 + 1) * Math.sin(v.z * 4.4 + 2); v.multiplyScalar(f); p.setXYZ(i, v.x, v.y, v.z); }
    geo.computeVertexNormals();
    const me = new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({ color: "#9c8f78", roughness: 0.8, emissive: "#1a150c" })); me.renderOrder = 4; return me;
  };
  return L;
}
