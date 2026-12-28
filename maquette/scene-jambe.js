/* Jambe droite en 3D (BodyParts3D) : peau en verre, os, artères avec le sang qui avance.
   Sert au pontage fémoral, au pontage du membre inférieur et à l'amputation. */
import * as M from "./moteur3d.js";
const { THREE, V } = M;

export function jambe(m) {
  const MAT = {
    peau: M.peauVerre(), os: M.os({ couleur: "#b8ad98", opacite: 0.6 }), os_bas_d: M.os({ couleur: "#b8ad98", opacite: 0.6 }),
    reins: M.muscle(new THREE.MeshPhysicalMaterial({ color: "#8e3b37", roughness: 0.5, transparent: true, opacity: 0.5, depthWrite: false }), 1.2),
    aorte: M.artere("#d23a30"), branches: M.artere("#d8332a"), int_d: M.artere("#d8332a"), profonde_d: M.artere("#d8332a"), axe_d: M.artere("#d8332a", { couleurBloc: "#c99a3c" }), mi_g: M.artere("#d8332a"),
  };
  const ART = ["aorte", "branches", "int_d", "profonde_d", "axe_d", "mi_g"];
  const ordre = { os: 1, os_bas_d: 1, reins: 2, peau: 7 }; ART.forEach((k) => (ordre[k] = 3));
  const J = { MAT, ART };
  J.charger = () => m.charger("../modeles3d/jambes", MAT, ordre).then(() => {
    const L = m.chemin("axe_d");
    // point de la ligne centrale de l'axe artériel droit à une hauteur donnée (sous l'aine)
    J.surAxe = (y) => { let b = L[0], i0 = L.findIndex((q) => q.y < 30); for (let i = i0; i < L.length; i++) if (Math.abs(L[i].y - y) < Math.abs(b.y - y)) b = L[i]; return b.clone(); };
    // distance (le long de l'artère, depuis l'aorte) du point de l'axe droit le plus proche
    const g = m.pieces.axe_d.geometry, p = g.attributes.position, d = g.attributes.dist, v = V(0, 0, 0);
    J.distEn = (pt) => { let best = 0, bd = 1e9; for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const q = v.distanceToSquared(pt); if (q < bd) { bd = q; best = d.getX(i); } } return best; };
    // origine de l'artère fémorale profonde
    const gp = m.pieces.profonde_d.geometry, pp = gp.attributes.position, dp = gp.attributes.dist; let k = 0;
    for (let i = 0; i < dp.count; i++) if (dp.getX(i) < dp.getX(k)) k = i;
    J.origineProfonde = V(pp.getX(k), pp.getY(k), pp.getZ(k));
  });
  // le sang avance dans toutes les artères (ondes)
  J.majSang = (h) => { for (const k of ART) MAT[k].userData.u.tps.value = h; MAT.peau.opacity = 0.42; };
  return J;
}

// pontage : zone bouchée sur l'axe droit, greffon qui la contourne, sang qui repasse
export function pontage(m, J, c) {
  const st = {};
  st.construire = () => {
    const A = J.surAxe(c.yHaut), B = J.surAxe(c.yBas);
    st.d0 = J.distEn(J.surAxe(c.bouche[0])); st.d1 = J.distEn(J.surAxe(c.bouche[1]));
    // greffon : part de l'artère saine au-dessus, passe en dedans (côté de la veine grande saphène), rejoint l'artère saine en dessous
    const n = 6, pts = [A];
    for (let i = 1; i < n; i++) { const s = i / n, q = A.clone().lerp(B, s), e = Math.sin(Math.PI * s); pts.push(q.add(V(c.decal[0] * e, 0, c.decal[1] * e))); }
    pts.push(B);
    st.courbe = M.courbe([A.clone().add(V(0.3, 0.5, 0.4)), ...pts, B.clone().add(V(0.3, -0.5, 0.4))]);
    st.matGreffon = M.artere("#d8332a", { couleurVide: "#7d5ea0", emissive: "#2a0710" });
    st.greffon = M.tubeCourbe(st.courbe, 0.42, st.matGreffon, 160, 16); st.greffon.renderOrder = 4; m.scene.add(st.greffon);
    st.sutures = [A, B].map((p) => { const s = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.05, 6, 24), new THREE.MeshPhysicalMaterial({ color: "#1d2a44", roughness: 0.5 })); s.position.copy(p); m.scene.add(s); return s; });
    st.sutures[0].quaternion.setFromUnitVectors(V(0, 0, 1), st.courbe.getTangentAt(0.03)); st.sutures[1].quaternion.setFromUnitVectors(V(0, 0, 1), st.courbe.getTangentAt(0.97));
    st.A = A; st.B = B;
  };
  // t : temps ; phases : bouchee (0..1), greffon (0..1 longueur posée), flux (0..1 sang dans le greffon)
  st.maj = (bouchee, pose, flux, h) => {
    const u = J.MAT.axe_d.userData.u; u.bloc0.value = st.d0; u.bloc1.value = st.d1; u.bloque.value = bouchee;
    u.pale.value = bouchee * (1 - flux);
    st.greffon.visible = pose > 0.003; st.greffon.userData.regler(Math.max(0.003, pose));
    st.sutures.forEach((s, i) => (s.visible = i === 0 ? pose > 0.05 : pose > 0.97));
    const ug = st.matGreffon.userData.u; ug.tps.value = h; ug.flux.value = flux; ug.pale.value = 1 - flux; ug.bloc0.value = -1; ug.bloc1.value = -1;
  };
  return st;
}
