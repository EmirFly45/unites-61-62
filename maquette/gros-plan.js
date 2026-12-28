/* Gros plan d'une artère en verre (schéma), posé à l'écart de l'anatomie : paroi en trois couches, plaque ou caillot,
   globules rouges, clamps, ouverture longitudinale, suture, sonde à ballonnet. L'artère est debout à l'écran : le sang monte. */
import * as M from "./moteur3d.js";
const { THREE, V, mix, clamp, lisse } = M;

export function grosPlan(m, o = {}) {
  const R = o.R || 2, LONG = o.L || 40, X0 = -LONG / 2, X1 = LONG / 2, PAROI = 0.5, A0 = Math.PI / 2;   // A0 : ligne d'ouverture, face à la caméra
  const zg = new THREE.Group(); zg.position.copy(o.position || V(160, 0, 0)); zg.rotation.z = Math.PI / 2; m.scene.add(zg); zg.updateMatrixWorld();
  const DS = THREE.DoubleSide;
  const E = { ouvre: 0, xa: -6, xb: 6, suture: 0, clamps: [0, 0], xClamps: [-13, 13], clampVis: [false, false],
    plaque: 0, ecrase: 0, plaqueLeve: 0, plaqueSort: 0, caillot: 0, caillotX: 0, sang: 1, vitesse: 1, sonde: null, ballon: 0, spatule: null,
    coupe: 0 };   // coupe = 1 : vue en coupe (la moitié avant de l'artère est enlevée pour voir dedans)
  const pos3 = (x, r, phi) => V(x, r * Math.cos(phi), r * Math.sin(phi));
  // pincement par les clamps
  const pince = (x) => { let f = 1; E.xClamps.forEach((xc, i) => { f *= 1 - 0.82 * E.clamps[i] * Math.exp(-(((x - xc) / 0.9) ** 2)); }); return f; };
  // écart de l'ouverture (radians) : seulement entre xa et xb, refermé par la suture depuis xa
  const ecart = (x) => { const dans = lisse(E.xa - 0.6, E.xa + 0.8, x) * (1 - lisse(E.xb - 0.8, E.xb + 0.6, x)); const xs = mix(E.xa - 1, E.xb + 1, E.suture);
    return 2.4 * E.ouvre * dans * (x < xs ? 0 : 1); };
  const angle = (x, u) => { const g = ecart(x); return A0 + g / 2 + u * (2 * Math.PI - g); };

  function surface(nx, nu, x0, x1, rayon, ang = angle) {
    const g = new THREE.BufferGeometry(), N = (nx + 1) * (nu + 1), pos = new Float32Array(N * 3), uv = new Float32Array(N * 2), idx = [];
    for (let i = 0; i <= nx; i++) for (let j = 0; j <= nu; j++) {
      const k = i * (nu + 1) + j; uv[k * 2] = i / nx; uv[k * 2 + 1] = j / nu;
      if (i < nx && j < nu) { const b = k + nu + 1; idx.push(k, b, k + 1, b, b + 1, k + 1); }
    }
    g.setIndex(idx); g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
    g.userData.maj = () => {
      for (let i = 0; i <= nx; i++) for (let j = 0; j <= nu; j++) {
        const x = mix(x0, x1, i / nx), a = ang(x, j / nu), v = pos3(x, rayon(x, a), a); pos.set([v.x, v.y, v.z], (i * (nu + 1) + j) * 3);
      }
      g.attributes.position.needsUpdate = true; g.computeVertexNormals();
    };
    g.userData.maj(); return g;
  }
  function bande(nx, x0, x1, cote, rIn, rOut) {   // tranche de la paroi le long d'un bord de l'ouverture
    const g = new THREE.BufferGeometry(), pos = new Float32Array((nx + 1) * 6), idx = [];
    for (let i = 0; i < nx; i++) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    g.setIndex(idx); g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.userData.maj = () => {
      for (let i = 0; i <= nx; i++) { const x = mix(x0, x1, i / nx), a = angle(x, cote), p = pos3(x, rIn(x), a), q = pos3(x, rOut(x), a); pos.set([p.x, p.y, p.z, q.x, q.y, q.z], i * 6); }
      g.attributes.position.needsUpdate = true; g.computeVertexNormals();
    };
    g.userData.maj(); return g;
  }
  const texParoi = M.texture("#c3463b", ["#9f2a22", "#de6a5d"], 240, 0, true); texParoi.repeat.set(5, 2);
  const texInterne = M.texture("#d9675a", ["#f19a8c", "#b8463b"], 200, 0, true); texInterne.repeat.set(5, 1);
  const texPlaque = M.texture("#eccb68", ["#f7e7a9", "#d8a53e", "#fff3c9", "#cf9b3d"], 420, 14, false); texPlaque.repeat.set(2, 1);
  const texCaillot = M.texture("#5e0d12", ["#7d141a", "#3d070a", "#9a2a2a"], 420, 10, false); texCaillot.repeat.set(2, 1);
  // paroi en verre : on voit le sang et la plaque à travers ; elle devient pleine quand elle est ouverte
  const matExt = new THREE.MeshPhysicalMaterial({ map: texParoi, bumpMap: texParoi, bumpScale: 2, roughness: 0.45, clearcoat: 0.6, side: DS, transparent: true, opacity: 0.42, depthWrite: false });
  const matInt = new THREE.MeshPhysicalMaterial({ map: texInterne, bumpMap: texInterne, bumpScale: 1.4, roughness: 0.35, clearcoat: 0.9, side: DS, transparent: true, opacity: 0.25, depthWrite: false });
  const rExt = (x) => (R + PAROI) * pince(x), rInt = (x) => R * pince(x);
  const gExt = surface(140, 48, X0, X1, (x) => rExt(x)), gInt = surface(140, 48, X0, X1, (x) => rInt(x));
  const ext = new THREE.Mesh(gExt, matExt), int = new THREE.Mesh(gInt, matInt); ext.renderOrder = 6; int.renderOrder = 5; zg.add(ext, int);
  const COUCHES = [[0, 0.12, "#f1b6ab"], [0.12, 0.38, "#c43f35"], [0.38, 0.5, "#ebc3b1"]];
  // vue en coupe : on garde la moitié arrière (z <= 0 dans le repère du gros plan) et on montre la tranche des couches
  const planCoupe = new THREE.Plane(V(0, 0, -1), 0.02), plans = [planCoupe];
  const tranche = (a, rIn, rOut, mat) => {
    const g = new THREE.BufferGeometry(), nx = 120, pos = new Float32Array((nx + 1) * 6), idx = [];
    for (let i = 0; i < nx; i++) { const k = i * 2; idx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); }
    g.setIndex(idx); g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.userData.maj = () => { for (let i = 0; i <= nx; i++) { const x = mix(X0, X1, i / nx), p = pos3(x, rIn(x), a), q = pos3(x, rOut(x), a); pos.set([p.x, p.y, p.z, q.x, q.y, q.z], i * 6); } g.attributes.position.needsUpdate = true; g.computeVertexNormals(); };
    g.userData.maj(); const me = new THREE.Mesh(g, mat); zg.add(me); return me;
  };
  const tranches = [];
  const bandes = [];
  for (const cote of [0, 1]) for (const [a, b, c] of COUCHES) {
    const g = bande(80, E.xa - 1, E.xb + 1, cote, (x) => (R + a) * pince(x), (x) => (R + b) * pince(x)); bandes.push(g);
    const me = new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.6, side: DS })); zg.add(me); g.userData.mesh = me;
  }
  // plaque (coque jaune contre la paroi, plus épaisse en haut et en bas)
  const pP = (x) => { const u = x / 5.2; return Math.abs(u) >= 1 ? 0 : 1.25 * (1 - u * u) ** 1.5; };
  const epP = (x, a) => E.plaque * pP(x) * (1 - 0.7 * E.ecrase) * (0.6 + 0.4 * Math.abs(Math.cos(a))) * (1 + 0.1 * Math.sin(3.1 * x + 2 * a) * Math.sin(5.3 * a - 1.7 * x));
  const plein = (x, u) => u * 2 * Math.PI;
  const matPlaque = new THREE.MeshPhysicalMaterial({ map: texPlaque, bumpMap: texPlaque, bumpScale: 5, roughness: 0.6, clearcoat: 0.4, side: DS });
  const plaqueG = new THREE.Group(); zg.add(plaqueG);
  const gPi = surface(90, 48, -5.3, 5.3, (x, a) => R - 0.02 - epP(x, a), plein), gPe = surface(90, 48, -5.3, 5.3, () => R - 0.02, plein);
  plaqueG.add(new THREE.Mesh(gPi, matPlaque), new THREE.Mesh(gPe, matPlaque));
  for (const a of [0, Math.PI]) {
    for (const [c0, c1, c] of COUCHES) tranches.push(tranche(a, (x) => (R + c0) * pince(x), (x) => (R + c1) * pince(x), new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.6, side: DS })));
    tranches.push(tranche(a, (x) => R - 0.02 - epP(x, a), () => R - 0.02, matPlaque));
  }
  const rLum = (x) => rInt(x) - (plaqueG.visible && E.plaqueLeve < 0.05 ? pP(x) * E.plaque * (1 - 0.7 * E.ecrase) * 0.85 : 0);
  // caillot (thrombus) : bouchon rouge sombre qui remplit l'artère
  const matCaillot = new THREE.MeshPhysicalMaterial({ map: texCaillot, bumpMap: texCaillot, bumpScale: 6, roughness: 0.5, clearcoat: 0.7, color: "#ffffff" });
  const prC = []; for (let i = 0; i <= 24; i++) { const s = i / 24, y = mix(-4.2, 4.2, s), r = (R - 0.06) * Math.pow(Math.sin(Math.PI * s), 0.35) * (1 + 0.05 * Math.sin(s * 23)); prC.push(new THREE.Vector2(Math.max(0.02, r), y)); }
  const gC = new THREE.LatheGeometry(prC, 40); gC.rotateZ(-Math.PI / 2);
  { const p = gC.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); const k = 1 + 0.07 * Math.sin(x * 2.3 + y * 3) * Math.cos(z * 2.7); p.setXYZ(i, x, y * k, z * k); } gC.computeVertexNormals(); }
  const caillot = new THREE.Mesh(gC, matCaillot); zg.add(caillot);
  // globules rouges
  const NG = 170, glob = new THREE.InstancedMesh(M.geoGlobule(0.3), new THREE.MeshPhysicalMaterial({ color: "#b5121b", roughness: 0.3, clearcoat: 0.8, sheen: 0.8, sheenColor: new THREE.Color("#ff6a6a") }), NG);
  glob.renderOrder = 1; zg.add(glob);
  const G = Array.from({ length: NG }, () => ({ x: mix(X0, X1, Math.random()), u: Math.sqrt(Math.random()) * 0.82, a: Math.random() * 6.283,
    q: new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.random() * 6, Math.random() * 6, 0)), w: (Math.random() - 0.5) * 2 }));
  const m4 = new THREE.Matrix4(), vt = V(0, 0, 0), qt = new THREE.Quaternion(), un = V(1, 1, 1), rien = V(0.001, 0.001, 0.001);
  // clamps vasculaires (deux mors qui se ferment en travers de l'artère, branches et anneaux)
  const metal = new THREE.MeshPhysicalMaterial({ color: "#c9d0d8", metalness: 1, roughness: 0.22 });
  function clampMesh() {
    const g = new THREE.Group(), L2 = R + PAROI + 1.6;
    const mors = [0, 1].map(() => { const b = new THREE.Mesh(new THREE.BoxGeometry(0.42, 2 * L2, 0.22), metal); g.add(b); return b; });
    const charniere = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.9, 16), metal); charniere.rotation.x = Math.PI / 2; charniere.position.y = L2 + 0.3; g.add(charniere);
    const branches = [-1, 1].map((s) => { const b = new THREE.Mesh(new THREE.BoxGeometry(0.34, 6, 0.24), metal); b.position.set(0, L2 + 3.4, s * 0.8); b.rotation.x = s * 0.18; g.add(b);
      const a = new THREE.Mesh(new THREE.TorusGeometry(0.8, 0.16, 10, 24), metal); a.position.set(0, L2 + 7, s * 1.9); g.add(a); return [b, a]; });
    g.userData.regler = (f) => { const e = mix(R + PAROI + 0.5, (R + PAROI) * 0.2 + 0.12, f); mors[0].position.set(0, 0, e); mors[1].position.set(0, 0, -e); };
    zg.add(g); return g;
  }
  const clamps = [clampMesh(), clampMesh()];
  // points de suture le long de l'ouverture
  const NS = 14, points = Array.from({ length: NS }, () => { const p = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.045, 6, 14, Math.PI * 1.3), new THREE.MeshPhysicalMaterial({ color: "#20305a", roughness: 0.4 })); zg.add(p); return p; });
  // sonde à ballonnet (Fogarty) : tige fine bleue, ballonnet en latex au bout
  const tige = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 1, 14), new THREE.MeshPhysicalMaterial({ color: "#2a63c9", roughness: 0.3, clearcoat: 1 })); tige.rotation.z = -Math.PI / 2; zg.add(tige);
  const ballon = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 20), new THREE.MeshPhysicalMaterial({ color: "#e8806a", roughness: 0.25, clearcoat: 1, transparent: true, opacity: 0.88 })); zg.add(ballon);
  // spatule qui décolle la plaque
  const spatule = new THREE.Mesh(new THREE.BoxGeometry(5, 0.08, 0.5), metal); zg.add(spatule);
  const gp = { zg, E, R, X0, X1, pos3 };
  gp.local = (v) => zg.localToWorld(v.clone());
  let refaire = 0;
  gp.maj = (dt, h) => {
    const cle = [E.ouvre, E.suture, E.clamps[0], E.clamps[1], E.plaque, E.ecrase].map((v) => v.toFixed(3)).join();
    if (cle !== refaire) { refaire = cle; for (const g of [gExt, gInt, gPi, ...bandes, ...tranches.map((t) => t.geometry)]) g.userData.maj(); }
    const enCoupe = E.coupe > 0.5;
    for (const mt of [matExt, matInt, matPlaque]) mt.clippingPlanes = enCoupe ? plans : null;
    tranches.forEach((t, i) => (t.visible = enCoupe && (i % 4 < 3 || (E.plaque > 0.01 && E.plaqueSort < 0.01))));
    const ouvert = E.ouvre > 0.01 && E.suture < 0.999;
    // ouverte, la paroi devient pleine (on regarde dedans) ; fermée, elle reste en verre
    matExt.opacity = enCoupe ? 1 : mix(0.42, 0.97, clamp(E.ouvre * 2)); matInt.opacity = enCoupe ? 1 : mix(0.25, 0.97, clamp(E.ouvre * 2));
    matExt.depthWrite = matInt.depthWrite = matExt.opacity > 0.9;
    bandes.forEach((g) => (g.userData.mesh.visible = ouvert));
    // plaque : décollée puis sortie en un bloc par l'ouverture
    plaqueG.visible = E.plaque > 0.01 && E.plaqueSort < 0.999;
    plaqueG.position.set(0, 0, 1.2 * E.plaqueLeve + 14 * E.plaqueSort); plaqueG.rotation.x = 0.25 * E.plaqueSort;
    // caillot
    caillot.visible = E.caillot > 0.01; caillot.scale.setScalar(E.caillot); caillot.position.x = E.caillotX;
    // clamps
    clamps.forEach((c, i) => { c.visible = E.clampVis[i]; c.position.x = E.xClamps[i]; c.userData.regler(E.clamps[i]); });
    // suture
    const xs = mix(E.xa - 1, E.xb + 1, E.suture);
    points.forEach((p, k) => { const x = mix(E.xa, E.xb, (k + 0.5) / NS); p.visible = E.suture > 0.001 && x < xs; p.position.copy(pos3(x, R + PAROI * 0.6, A0)); p.rotation.set(0, Math.PI / 2, Math.PI / 2); });
    // sonde de Fogarty
    tige.visible = ballon.visible = E.sonde !== null;
    if (tige.visible) { const xb = E.sonde, l = xb - (X0 - 8); tige.scale.set(1, l, 1); tige.position.set((xb + X0 - 8) / 2, 0, 0);
      const rb = mix(0.26, R * 0.95, E.ballon); ballon.position.set(xb + 0.3, 0, 0); ballon.scale.set(mix(0.5, 1.6, E.ballon), rb, rb); }
    spatule.visible = E.spatule !== null; if (spatule.visible) { spatule.position.set(E.spatule, R - 0.15, 0.4); spatule.rotation.set(0, 0, 0); }
    // globules : s'arrêtent sous les clamps, accélèrent dans le rétrécissement, bloqués par le caillot
    const bloque = Math.max(E.clamps[0], E.clamps[1]) > 0.6 || (E.caillot > 0.5 && E.ballon < 0.5);
    G.forEach((g, k) => {
      const rl = Math.max(0.35, rLum(g.x)), v = E.vitesse * 4 * clamp((R * R) / (rl * rl), 1, 3.2) * (bloque ? 0 : 1);
      g.x += v * dt; if (g.x > X1) { g.x = X0; g.u = Math.sqrt(Math.random()) * 0.82; }
      const dansC = E.caillot > 0.5 && Math.abs(g.x - E.caillotX) < 4.3, dansB = E.ballon > 0.3 && Math.abs(g.x - E.sonde) < 1.8;
      const vis = k / NG < E.sang && !dansC && !dansB && !(ouvert && g.x > E.xa - 1 && g.x < E.xb + 1);
      const rr = Math.min(g.u * rl, rl - 0.3);
      g.q.multiply(qt.setFromAxisAngle(M.AY, g.w * dt));
      m4.compose(vt.set(g.x, rr * Math.cos(g.a), rr * Math.sin(g.a)), g.q, vis ? un : rien); glob.setMatrixAt(k, m4);
    });
    glob.instanceMatrix.needsUpdate = true;
  };
  // caméra : position et cible dans le repère du gros plan (artère debout), avec du recul pour l'écran du téléphone
  gp.camera = (pos, cible, recul = 1.6) => { const c = V(...cible), p = V(...pos).sub(c).multiplyScalar(recul).add(c); m.camera.position.copy(zg.localToWorld(p)); m.camera.lookAt(zg.localToWorld(c)); };
  gp.montrer = (v) => { zg.visible = v; };
  return gp;
}
