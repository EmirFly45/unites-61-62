/* Gros plan de la racine de l'aorte (schéma en 3D, à l'écart de l'anatomie) : sortie du ventricule gauche, anneau,
   trois sigmoïdes qui s'ouvrent (systole) et se ferment (diastole), sinus, naissance des deux coronaires, aorte ascendante.
   Options : calcaire (rétrécissement), végétations et sigmoïde détruite (endocardite, fuite), aorte ouverte,
   racine dilatée ou retirée, valve mécanique ou biologique, tube prothétique, coronaires détachées puis réimplantées.
   Repère local : le sang monte selon +y ; l'anneau est en y = 0. */
import * as M from "./moteur3d.js";
const { THREE, V, mix, clamp, lisse } = M;

export function racine(m, o = {}) {
  const o0 = o;
  const R = 1.4, YS = 3.2, YH = o.YH || 9, DS = THREE.DoubleSide;
  const zg = new THREE.Group(); zg.position.copy(o.position || V(260, 0, 0)); m.scene.add(zg);
  const E = { ouvreMax: 1, calc: 0, retire: 0, veg: 0, detruit: 0, flux: 1, dilat: 0, racine: 1, coupe: 0,
    meca: 0, bio: 0, tube: 0, coupeAvant: 1, aorteHaute: 1, tubeValve: 0, coro: 0, coroTube: 0, suture: 0, sutureHaut: 0, tubeGlisse: 0, sangDevant: 0, cuspes: 1, battre: 1, freq: 0.85, regurg: 0, opaque: 0 };
  const TH = [Math.PI / 2, Math.PI / 2 + 2 * Math.PI / 3, Math.PI / 2 + 4 * Math.PI / 3];   // centre des 3 sigmoïdes (la 1re face à la caméra)
  const bulge = (y, phi) => { if (y < 0 || y > YS) return 0; const b = Math.sin(Math.PI * y / YS); return b * (0.28 + 0.9 * E.dilat) * (0.5 + 0.5 * Math.cos(3 * (phi - TH[0]))) + b * 0.9 * E.dilat * 0.4; };
  const rParoi = (y, phi) => R * (1 + bulge(y, phi)) * (y > YS ? 1 + 0.15 * E.dilat * Math.max(0, 1 - (y - YS) / 3) : 1);
  function surf(nx, nu, fn) {
    const g = new THREE.BufferGeometry(), pos = new Float32Array((nx + 1) * (nu + 1) * 3), idx = [];
    for (let i = 0; i < nx; i++) for (let j = 0; j < nu; j++) { const k = i * (nu + 1) + j, b = k + nu + 1; idx.push(k, b, k + 1, b, b + 1, k + 1); }
    g.setIndex(idx); g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.userData.maj = () => { const v = V(0, 0, 0); for (let i = 0; i <= nx; i++) for (let j = 0; j <= nu; j++) { fn(i / nx, j / nu, v); pos.set([v.x, v.y, v.z], (i * (nu + 1) + j) * 3); } g.attributes.position.needsUpdate = true; g.computeVertexNormals(); };
    g.userData.maj(); return g;
  }
  // paroi : racine (sinus) et aorte ascendante, en verre
  const matParoi = () => new THREE.MeshPhysicalMaterial({ color: o.couleur || "#d9564c", roughness: 0.35, clearcoat: 0.8, transparent: true, opacity: 0.28, depthWrite: false, side: DS });
  const mRac = matParoi(), mAo = matParoi();
  const gRac = surf(30, 60, (a, b, v) => { const y = mix(0, YS + 0.2, a), phi = b * 2 * Math.PI, r = rParoi(y, phi); v.set(r * Math.cos(phi), y, r * Math.sin(phi)); });
  const gAo = surf(20, 48, (a, b, v) => { const y = mix(YS + 0.2, YH, a), phi = b * 2 * Math.PI, r = rParoi(y, phi); v.set(r * Math.cos(phi), y, r * Math.sin(phi)); });
  // vue en coupe : la moitié avant de la paroi est enlevée (on voit les sigmoïdes)
  const plan = [new THREE.Plane(V(0, 0, -1), 0.05)];
  const rac = new THREE.Mesh(gRac, mRac), ao = new THREE.Mesh(gAo, mAo); rac.renderOrder = ao.renderOrder = 6; zg.add(rac, ao);
  // face interne de la paroi, rouge sombre (la lumière de l'aorte, pleine de sang) : les sigmoïdes claires ressortent dessus
  const matIn = () => new THREE.MeshStandardMaterial({ color: "#6a141a", emissive: "#3a070b", roughness: 0.6, metalness: 0, transparent: true, opacity: 0.92, depthWrite: false, side: DS });
  const mRacIn = matIn(), mAoIn = matIn();
  const racIn = new THREE.Mesh(gRac, mRacIn), aoIn = new THREE.Mesh(gAo, mAoIn); racIn.renderOrder = aoIn.renderOrder = 1; rac.add(racIn); ao.add(aoIn);
  // sortie du ventricule gauche (muscle)
  // o.ventricule "dome" : le haut du ventricule, arrondi comme sur le cœur (pas un cône qui fait entonnoir)
  const RD = 3.6, th0 = Math.asin(R * 1.05 / RD);
  const geoVg = o.ventricule === "dome" ? new THREE.SphereGeometry(RD, 56, 20, 0, 2 * Math.PI, th0, Math.PI * 0.42 - th0) : new THREE.CylinderGeometry(R * 1.05, R * 1.9, 4.2, 40, 1, true);
  const vg = new THREE.Mesh(geoVg, M.muscle(new THREE.MeshPhysicalMaterial({ color: "#7e1f27", roughness: 0.55, transparent: true, opacity: 0.85, depthWrite: false, side: DS })));
  vg.position.y = o.ventricule === "dome" ? -RD * Math.cos(th0) : -2.15; vg.renderOrder = 5; zg.add(vg);
  // anneau
  const anneau = new THREE.Mesh(new THREE.TorusGeometry(R * 1.01, 0.09, 10, 60), new THREE.MeshPhysicalMaterial({ color: "#e8cdb8", roughness: 0.6 }));
  anneau.rotation.x = Math.PI / 2; zg.add(anneau);
  // sigmoïdes
  const texC = M.texture("#f3e6cc", ["#fbf3e2", "#dcc6a0"], 160, 6, false);
  const matC = o.cuspe ? new THREE.MeshStandardMaterial({ map: texC, roughness: 0.62, metalness: 0, side: DS, transparent: true })   // sigmoïdes mates, couleur de tissu (vue sur le cœur)
    : new THREE.MeshPhysicalMaterial({ map: texC, roughness: 0.5, sheen: 0.7, sheenColor: new THREE.Color("#ffffff"), clearcoat: 0.3, side: DS, transparent: true });
  let ouv = 0;   // ouverture de la valve native (0 fermée, 1 ouverte)
  const cusp = (k, rr = R, h0 = 2.2, hFree = 1.65) => (u, v, P) => {
    const th = TH[k], phi = th + (u - 0.5) * 2 * Math.PI / 3, s = Math.sin(Math.PI * u);
    const yAtt = h0 * (1 - s), att = V(rr * Math.cos(phi), yAtt, rr * Math.sin(phi));
    // bord libre : fermé = vers le centre (deux segments vers les commissures) ; ouvert = contre la paroi
    const c1 = th - Math.PI / 3, c2 = th + Math.PI / 3, w = Math.abs(2 * u - 1), ca = u < 0.5 ? c1 : c2;
    let o = clamp(ouv * (k === 0 ? 1 - 0.55 * E.detruit : 1));
    const ferme = V(rr * 0.98 * w * Math.cos(ca), hFree, rr * 0.98 * w * Math.sin(ca)), ouvert = V(rr * 0.8 * Math.cos(phi), h0 * 0.98, rr * 0.8 * Math.sin(phi));
    const bord = ferme.lerp(ouvert, o);
    if (k === 0 && E.detruit > 0) bord.lerp(att, 0.45 * E.detruit * s);   // sigmoïde déchirée : bord libre raccourci, elle ne ferme plus
    P.copy(bord).lerp(att, v);
    // ventre de la sigmoïde (poche)
    const ventre = Math.sin(Math.PI * v) * s * (1 - o) * (o0.ventre || 0.45);
    P.y -= ventre; P.x *= 1 + 0.1 * Math.sin(Math.PI * v) * (1 - o); P.z *= 1 + 0.1 * Math.sin(Math.PI * v) * (1 - o);
  };
  const cusps = [0, 1, 2].map((k) => { const g = surf(18, 12, cusp(k)); const me = new THREE.Mesh(g, matC); me.renderOrder = o.cuspe ? 8 : 3; zg.add(me); return me; });
  // o.bords : le bord libre et l'attache de chaque sigmoïde soulignés d'un trait, pour bien voir les trois sigmoïdes
  const traits = o.bords ? [0, 1, 2].map((k) => { const n = 40, g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array((2 * n + 2) * 3), 3));
    const l = new THREE.Line(g, new THREE.LineBasicMaterial({ color: o.bords })); l.renderOrder = 4; zg.add(l);
    l.userData.maj = () => { const f = cusp(k), P = V(0, 0, 0), a = g.attributes.position;
      for (let i = 0; i <= n; i++) { f(i / n, 0, P); a.setXYZ(i, P.x, P.y + 0.01, P.z); }
      for (let i = 0; i <= n; i++) { f(1 - i / n, 1, P); a.setXYZ(n + 1 + i, P.x, P.y, P.z); }
      a.needsUpdate = true; }; return l; }) : [];
  if (o.cuspe) { matC.depthTest = false;
    // le fond, sous la valve : la chambre de chasse du ventricule, sombre (on la voit quand la valve s'ouvre)
    const fond = new THREE.Mesh(new THREE.CircleGeometry(R * 0.99, 48), new THREE.MeshBasicMaterial({ color: "#3a0609", depthTest: false, transparent: true }));
    fond.rotation.x = -Math.PI / 2; fond.position.y = 0.2; fond.renderOrder = 7; zg.add(fond); }   // vue sur le cœur : le muscle du modèle traverse la racine, les sigmoïdes passent devant
  // calcaire (rétrécissement) et végétations (endocardite)
  const geoNod = new THREE.IcosahedronGeometry(1, 1); { const p = geoNod.attributes.position; for (let i = 0; i < p.count; i++) { const f = 0.75 + 0.5 * Math.abs(Math.sin(i * 12.9898) * 0.7); p.setXYZ(i, p.getX(i) * f, p.getY(i) * f, p.getZ(i) * f); } geoNod.computeVertexNormals(); }
  const nod = (n, couleur, rough) => { const im = new THREE.InstancedMesh(geoNod, new THREE.MeshPhysicalMaterial({ color: couleur, roughness: rough, clearcoat: 0.3 }), n); im.renderOrder = 4; zg.add(im);
    im.userData.pts = Array.from({ length: n }, (_, i) => ({ k: i % 3, u: 0.15 + 0.7 * Math.random(), v: 0.2 + 0.7 * Math.random(), s: 0.08 + 0.12 * Math.random() })); return im; };
  const calc = nod(36, "#f1ead2", 0.85), veg = nod(18, "#b9a77a", 0.6);
  if (o.cuspe) for (const im of [calc, veg]) { im.material.depthTest = false; im.material.transparent = true; im.renderOrder = 9; im.material.color.set("#fff6d8"); im.userData.pts.forEach((p) => (p.s *= 1.4)); }   // le calcaire passe devant les sigmoïdes
  veg.userData.pts.forEach((p, i) => { p.k = i < 10 ? 0 : i % 3; p.v = 0.02 + 0.18 * Math.random(); p.s = 0.12 + 0.16 * Math.random(); });
  const fns = [0, 1, 2].map((k) => cusp(k)), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), tmp = V(0, 0, 0), sc = V(1, 1, 1);
  const placer = (im, f, vis) => { im.visible = f > 0.01 && vis; im.userData.pts.forEach((p, i) => { fns[p.k](p.u, p.v, tmp); sc.setScalar(p.s * f); m4.compose(tmp, q, sc); im.setMatrixAt(i, m4); }); im.instanceMatrix.needsUpdate = true; };
  // coronaires : naissent des sinus gauche et droit
  const ostium = (th) => V(rParoi(1.9, th) * Math.cos(th), 1.9, rParoi(1.9, th) * Math.sin(th));
  const coroG = new THREE.Group(), coroD = new THREE.Group(); zg.add(coroG, coroD);
  const matCor = M.artere("#d8332a");
  [[coroG, TH[1]], [coroD, TH[2]]].forEach(([g, th]) => {
    const a = ostium(th), d = V(Math.cos(th), 0, Math.sin(th));
    const c = M.courbe([a.clone().addScaledVector(d, -0.05), a.clone().addScaledVector(d, 1.2).add(V(0, 0.1, 0)), a.clone().addScaledVector(d, 2.6).add(V(0, -0.6, 0)), a.clone().addScaledVector(d, 3.6).add(V(0, -2, 0))]);
    const t = M.tubeCourbe(c, 0.26, matCor, 40, 10); t.renderOrder = 4; g.add(t); g.userData.tube = t;
    const bouton = new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.08, 8, 24), new THREE.MeshPhysicalMaterial({ color: "#c9493f", roughness: 0.5 }));
    bouton.position.copy(a); bouton.quaternion.setFromUnitVectors(V(0, 0, 1), d); g.add(bouton);
    const pts = new THREE.Group(); for (let i = 0; i < 10; i++) { const s = new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.025, 5, 10, Math.PI * 1.4), new THREE.MeshPhysicalMaterial({ color: "#1d2a44" })); const an = i / 10 * 2 * Math.PI; s.position.set(0.55 * Math.cos(an), 0.55 * Math.sin(an), 0); pts.add(s); }
    pts.position.copy(a); pts.quaternion.copy(bouton.quaternion); g.add(pts);
    Object.assign(g.userData, { d, bouton, pts, a, th, r0: Math.hypot(a.x, a.z) });
  });
  // valve mécanique : anneau de carbone, collerette de tissu, deux ailettes qui pivotent
  const meca = new THREE.Group(); zg.add(meca);
  const carbone = new THREE.MeshPhysicalMaterial({ color: "#3b3f46", metalness: 0.6, roughness: 0.18, clearcoat: 1 });
  const bague = new THREE.Mesh(new THREE.CylinderGeometry(R * 0.9, R * 0.9, 0.5, 48, 1, true), new THREE.MeshPhysicalMaterial({ color: "#9aa3ad", metalness: 1, roughness: 0.25, side: DS })); bague.position.y = 0.25; meca.add(bague);
  const col = new THREE.Mesh(new THREE.TorusGeometry(R * 0.98, 0.16, 12, 48), new THREE.MeshPhysicalMaterial({ color: "#f3f0e8", roughness: 0.9, sheen: 0.6 })); col.rotation.x = Math.PI / 2; col.position.y = 0.05; meca.add(col);
  const ailettes = [-1, 1].map((s) => { const piv = new THREE.Group(); piv.position.set(s * 0.12, 0.3, 0);
    const half = new THREE.Mesh(new THREE.CylinderGeometry(R * 0.86, R * 0.86, 0.05, 32, 1, false, s > 0 ? 0 : Math.PI, Math.PI), carbone);
    half.position.x = 0; piv.add(half); meca.add(piv); return { piv, s }; });
  // valve biologique : trois montants et trois feuillets
  const bio = new THREE.Group(); zg.add(bio);
  const matBio = new THREE.MeshPhysicalMaterial({ color: o.ventricule === "coeur" ? "#ffc935" : "#efe0c4", emissive: o.ventricule === "coeur" ? "#6b4a00" : "#000000", roughness: 0.55, sheen: 0.5, side: DS, transparent: true });
  const fBio = [0, 1, 2].map((k) => cusp(k, R * 0.86, 1.9, 1.5)), cBio = fBio.map((f) => { const g = surf(16, 10, f); const me = new THREE.Mesh(g, matBio); bio.add(me); return g; });
  TH.forEach((th) => { const p = th - Math.PI / 3, post = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.12, 1.9, 8), new THREE.MeshPhysicalMaterial({ color: "#f3f0e8", roughness: 0.9 })); post.position.set(R * 0.86 * Math.cos(p), 0.95, R * 0.86 * Math.sin(p)); bio.add(post); });
  const colB = col.clone(); bio.add(colB);
  // ---------- contraste (vue sur le cœur entier) : la valve ressort nettement sur le cœur atténué ----------
  // cordon : un trait épais (petit tube) dont on déplace les points à chaque image
  const cordon = (n, r, couleur, ordre, boucle = false) => {
    const NR = 6, pos = new Float32Array(n * NR * 3), idx = [];
    for (let i = 0; i < n - 1 + (boucle ? 1 : 0); i++) for (let j = 0; j < NR; j++) { const a0 = i * NR + j, a1 = i * NR + (j + 1) % NR, b0 = ((i + 1) % n) * NR + j, b1 = ((i + 1) % n) * NR + (j + 1) % NR; idx.push(a0, b0, a1, a1, b0, b1); }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setIndex(idx);
    const me = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: couleur, depthTest: false, transparent: true, side: DS })); me.renderOrder = ordre; me.frustumCulled = false;
    const T = V(0, 0, 0), N = V(0, 0, 0), B = V(0, 0, 0), P = V(0, 0, 0);
    me.userData.maj = (pts) => { const a = g.attributes.position;
      for (let i = 0; i < n; i++) { const p0 = pts[Math.max(0, i - 1)], p1 = pts[Math.min(n - 1, i + 1)]; T.subVectors(p1, p0).normalize();
        N.set(0, 1, 0); if (Math.abs(T.y) > 0.9) N.set(1, 0, 0); B.crossVectors(T, N).normalize(); N.crossVectors(B, T);
        for (let j = 0; j < NR; j++) { const an = j / NR * Math.PI * 2; P.copy(pts[i]).addScaledVector(N, Math.cos(an) * r).addScaledVector(B, Math.sin(an) * r); a.setXYZ(i * NR + j, P.x, P.y, P.z); } }
      a.needsUpdate = true; };
    return me; };
  const contraste = o.ventricule === "coeur";
  const NC = 41, contours = [], anneauC = []; let halo = null; const contoursBio = [];
  if (contraste) {
    // sigmoïdes blanc-crème franc, opaques, toujours par-dessus le cœur ; contour foncé et épais
    // jaune doré : la seule chose de cette couleur à l'écran (le reste est rouge, rose, orange, bleu ou gris)
    matC.map = null; matC.vertexColors = true; matC.roughness = 0.5; if (matC.emissive) { matC.emissive.set("#6b4a00"); matC.emissiveIntensity = 0.55; }
    matC.depthTest = false; matC.needsUpdate = true; cusps.forEach((c) => (c.renderOrder = 20));
    // ombre douce entre les sigmoïdes : plus sombre près du bord libre (l'étoile de fermeture) et des commissures
    cusps.forEach((c) => { const g = c.geometry, n = g.attributes.position.count, col = new Float32Array(n * 3);
      for (let i = 0; i <= 18; i++) for (let j = 0; j <= 12; j++) { const u = i / 18, v = j / 12, w = Math.abs(2 * u - 1), f = 1 - 0.32 * Math.pow(1 - v, 4) - 0.22 * Math.pow(w, 5); col.set([f, f, f], (i * 13 + j) * 3); }
      g.setAttribute("color", new THREE.BufferAttribute(col, 3)); });
    // halo : une lueur dorée douce derrière la valve
    { const cv = document.createElement("canvas"); cv.width = cv.height = 128; const x = cv.getContext("2d"), gr = x.createRadialGradient(64, 64, 10, 64, 64, 64);
      gr.addColorStop(0, "rgba(255,225,120,0.75)"); gr.addColorStop(0.5, "rgba(255,210,80,0.3)"); gr.addColorStop(1, "rgba(255,200,60,0)"); x.fillStyle = gr; x.fillRect(0, 0, 128, 128);
      halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), depthTest: false, depthWrite: false, transparent: true, opacity: 0.8 }));
      halo.scale.setScalar(R * 4.2); halo.position.y = 1.3; halo.renderOrder = 17; zg.add(halo); }
    // contour fin, brun doré (même famille de couleur)
    for (let k = 0; k < 3; k++) { const c = cordon(2 * NC, 0.028, "#7a4f06", 21, true); zg.add(c); contours.push(c); }
    const an = cordon(64, 0.035, "#7a4f06", 21, true); zg.add(an); anneauC.push(an);
    { const pts = []; for (let i = 0; i < 64; i++) { const t = i / 64 * Math.PI * 2; pts.push(V(R * 1.01 * Math.cos(t), 0, R * 1.01 * Math.sin(t))); } an.userData.maj(pts); }
    for (const im of [calc, veg]) { im.material.depthTest = false; im.material.transparent = true; im.renderOrder = 22; }
    col.material.color.set("#e0a21a");
    carbone.color.set("#2b2d33"); bague.material.color.set("#d9a520");   // valve mécanique : ailettes sombres et bague dorée, bien distinctes du tube gris   // collerette de la prothèse : même doré que la valve
    for (let k = 0; k < 3; k++) { const c = cordon(2 * NC, 0.028, "#7a4f06", 21, true); bio.add(c); contoursBio.push(c); }
    for (const grp of [bio, meca]) grp.traverse((x) => { if (x.isMesh) { x.material.depthTest = false; x.material.transparent = true; x.renderOrder = 20; } });
  }
  const bordsTube = contraste ? [0, 1].map(() => { const c = cordon(49, 0.07, "#4d5663", 23); zg.add(c); return c; }) : [];
  // tube prothétique (tissu)
  const tubeMat = M.matProthese(); tubeMat.transparent = true;
  if (contraste) { tubeMat.color.set("#aab2bd"); tubeMat.depthTest = false; }   // tube : gris clair tissé, bien différent de la valve crème
  const tube = new THREE.Mesh(new THREE.CylinderGeometry(R * (contraste ? 1.16 : 1.08), R * (contraste ? 1.16 : 1.08), YH - 0.1, 48, 1, true), tubeMat)   /* vue sur le cœur : assez large pour que la valve soit entièrement dedans */; tube.position.y = (YH - 0.1) / 2 + 0.05; tube.renderOrder = contraste ? 18 : 6; zg.add(tube);
  // vue sur le cœur : le tube en deux parois, la paroi du fond derrière la valve, la paroi de devant par-dessus (la valve est DANS le tube)
  let tubeAv = null, matAv = null;
  if (contraste) { tubeMat.side = THREE.BackSide; matAv = tubeMat.clone(); matAv.side = THREE.FrontSide; tubeAv = new THREE.Mesh(tube.geometry, matAv); tubeAv.renderOrder = 22; tube.add(tubeAv); }
  // points de suture sur l'anneau
  const sut = new THREE.Group(); zg.add(sut);
  for (let i = 0; i < 24; i++) { const an = i / 24 * 2 * Math.PI, s = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.025, 5, 10, Math.PI * 1.3), new THREE.MeshPhysicalMaterial({ color: "#2a3f8a" })); s.position.set(R * 1.02 * Math.cos(an), 0.08, R * 1.02 * Math.sin(an)); s.rotation.y = -an; sut.add(s); }
  const sutH = new THREE.Group(); zg.add(sutH);   // ligne de suture en haut du tube (raccord à l'aorte ascendante)
  for (let i = 0; i < 24; i++) { const an = i / 24 * 2 * Math.PI, s = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.025, 5, 10, Math.PI * 1.3), new THREE.MeshPhysicalMaterial({ color: "#2a3f8a" })); s.position.set(R * 1.18 * Math.cos(an), YH - 0.05, R * 1.18 * Math.sin(an)); s.rotation.y = -an; sutH.add(s); }
  if (contraste) sut.children.forEach((x, i) => { const an = i / 24 * 2 * Math.PI; x.position.set(R * 1.15 * Math.cos(an), 0.08, R * 1.15 * Math.sin(an)); });   // points du bas : entre l'anneau de la valve et le bas du tube
  if (contraste) for (const g of [sut, sutH]) g.children.forEach((x) => { x.material.depthTest = false; x.material.transparent = true; x.material.color.set("#1d3fa8"); x.renderOrder = 21; x.scale.setScalar(1.5); });
  // globules rouges
  const NG = 70, glob = new THREE.InstancedMesh(M.geoGlobule(0.22), new THREE.MeshPhysicalMaterial({ color: o.sang || "#b5121b", roughness: 0.3, clearcoat: 0.8 }), NG); glob.renderOrder = 2; zg.add(glob);
  const G = Array.from({ length: NG }, () => ({ y: mix(-4, YH, Math.random()), a: Math.random() * 6.28, r: Math.sqrt(Math.random()) * 0.85, q: new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.random() * 6, Math.random() * 6, 0)) }));
  if (o.coronaires === false) { coroG.visible = coroD.visible = false; }
  const rp = { zg, E, R, YS, YH, TH, ostium, coroG, coroD, vg, mats: [mRac, mAo, vg.material], glob };
  rp.local = (v) => zg.localToWorld(v.clone());
  rp.montrer = (v) => (zg.visible = v);
  // position de caméra donnée dans le repère de la racine -> [position, cible] dans la scène
  rp.pose = (pos, cible, recul = 1.5) => { const c = V(...cible), p = V(...pos).sub(c).multiplyScalar(recul).add(c), r = rp.repere || zg; return [r.localToWorld(p), r.localToWorld(c)]; };
  rp.viser = ([p, c]) => { m.camera.position.copy(p); m.camera.lookAt(c); m.camera.updateMatrixWorld(); };
  rp.camera = (pos, cible, recul = 1.5) => rp.viser(rp.pose(pos, cible, recul));
  // passage progressif d'une vue à l'autre (s de 0 à 1) : on zoome sans couper l'image
  rp.melanger = ([p1, c1], [p2, c2], s) => [p1.clone().lerp(p2, s), c1.clone().lerp(c2, s)];
  // la racine est posée dans le cœur du modèle (BodyParts3D), à la place de sa valve aortique :
  // axe = sortie du ventricule gauche vers l'aorte ascendante ; la coronaire gauche tournée vers le tronc commun du modèle
  // (o.valve / o.vaisseau : la valve pulmonaire et le tronc pulmonaire pour la racine pulmonaire de l'intervention de Ross)
  rp.dansCoeur = (H, ech = 0.9, decal = 0.7, o = {}) => {
    const c = H.R(o.valve || "valve_ao"), n1 = H.R(o.vaisseau || "aorte_asc").sub(c).normalize();
    let a = n1;
    if (!o.valve) { const sa = H.R("sigm_ant"), n2 = H.R("sigm_g").sub(sa).cross(H.R("sigm_d").sub(sa)).normalize(); if (n2.dot(n1) < 0) n2.negate(); a = n1.add(n2).normalize(); }
    if (o.redresser) a.lerp(V(0, 1, 0), o.redresser).normalize();   // axe un peu redressé (la racine ne se couche pas sur sa voisine)
    const u = o.valve ? V(1, 0, 0) : H.R("tronc_cg").sub(c); u.addScaledVector(a, -u.dot(a)).normalize();
    const v = u.clone().cross(a), b = -TH[1], ex = u.clone().multiplyScalar(Math.cos(b)).addScaledVector(v, Math.sin(b)), ez = ex.clone().cross(a);
    zg.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(ex, a, ez)); zg.scale.setScalar(ech);
    zg.position.copy(c).addScaledVector(a, -decal); zg.updateMatrixWorld(true);
    // repère des vues de caméra : même axe que la racine, mais tourné vers l'avant du cœur (la caméra ne passe jamais derrière)
    const ez2 = V(0, 0, 1).addScaledVector(a, -a.z).normalize(), ex2 = a.clone().cross(ez2);
    rp.repere = new THREE.Object3D(); rp.repere.position.copy(zg.position); rp.repere.scale.setScalar(ech);
    rp.repere.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(ex2, a, ez2)); rp.repere.updateMatrixWorld(true);
    if (!o.valve && o0.coronaires !== false) rp.raccorder(H);
  };
  // dans le cœur : chaque coronaire du schéma part de son sinus et rejoint, en restant courte, la vraie coronaire du modèle
  // (plaquée sur la surface du cœur) : plus d'arc libre qui flotte
  rp.raccorder = (H) => {
    const proche = (noms, w) => { let best = null, dm = Infinity; const q = V(0, 0, 0);
      for (const n of noms) { const pc = m.pieces[n]; if (!pc) continue; pc.updateMatrixWorld(true);
        pc.traverse((me) => { const pos = me.geometry && me.geometry.attributes.position; if (!pos) return;
          for (let i = 0; i < pos.count; i += 3) { q.fromBufferAttribute(pos, i).applyMatrix4(me.matrixWorld); const d = q.distanceToSquared(w); if (d < dm) { dm = d; best = q.clone(); } } }); }
      return best; };
    [[coroG, ["iva", "cx"]], [coroD, ["cd"]]].forEach(([g, noms]) => {
      const { a, d, tube } = g.userData, w = zg.localToWorld(a.clone()), cible = proche(noms, w); if (!cible) return;
      const f = zg.worldToLocal(cible.clone()), mi = a.clone().lerp(f, 0.5).addScaledVector(d, 0.5);
      const c = M.courbe([a.clone().addScaledVector(d, -0.05), a.clone().addScaledVector(d, 0.6), mi, f]);
      const nt = M.tubeCourbe(c, 0.24, tube.material, 30, 10); nt.renderOrder = 4; g.remove(tube); g.add(nt); g.userData.tube = nt;
    });
  };
  rp.systole = 0;
  let cle = "";
  rp.maj = (dt, h) => {
    if (rp.repere) { rp.repere.position.copy(zg.position); rp.repere.updateMatrixWorld(true); }   // la racine peut bouger (Ross)
    // cycle : systole (le sang sort, la valve s'ouvre) puis diastole (elle se ferme)
    const ph = (h * E.freq) % 1, sys = E.battre * Math.sin(Math.PI * clamp(ph / 0.4)); rp.systole = sys;
    ouv = sys * E.ouvreMax;
    const k = [E.dilat, E.calc].map((x) => x.toFixed(3)).join();
    if (k !== cle) { cle = k; gRac.userData.maj(); gAo.userData.maj(); }
    cusps.forEach((c) => c.geometry.userData.maj());
    traits.forEach((l) => { l.visible = E.cuspes * (1 - E.retire) > 0.01; l.userData.maj(); });
    // sigmoïdes : épaissies et jaunies par le calcaire ; retirées par le chirurgien
    matC.color.set(contraste ? "#ffb703" : o.cuspe || o.teinte || "#ffffff").lerp(new THREE.Color("#d9c79a"), E.calc);
    matC.opacity = E.cuspes * (1 - E.retire); cusps.forEach((c) => (c.visible = matC.opacity > 0.01));
    if (contraste) { const vis = matC.opacity > 0.01;
      contours.forEach((c, k) => { c.visible = vis; c.material.opacity = matC.opacity; if (!vis) return; const f = cusp(k), pts = [];
        for (let i = 0; i < NC; i++) { const P = V(0, 0, 0); f(i / (NC - 1), 0, P); pts.push(P); }          // bord libre
        for (let i = 0; i < NC; i++) { const P = V(0, 0, 0); f(1 - i / (NC - 1), 1, P); pts.push(P); }      // attache sur la paroi
        c.userData.maj(pts); });
      anneauC.forEach((a) => (a.visible = E.racine > 0.01 || E.tube > 0.5 || vis));
      if (halo) { halo.material.opacity = 0.8 * Math.max(matC.opacity, E.bio, E.meca) * (1 - clamp(E.tube * 2 - 0.8)) * (1 - (E.sansHalo || 0)); halo.visible = (vis || E.bio > 0.5 || E.meca > 0.5) && halo.material.opacity > 0.01; } }   // dans le tube : plus de halo qui déborde
    placer(calc, E.calc * (1 - E.retire), true); placer(veg, E.veg * (1 - E.retire), true);
    // le plan de coupe est en coordonnées de la scène : on enlève la moitié de la paroi tournée vers la caméra
    if (rp.repere) plan[0].set(V(0, 0, -1), 0.05).applyMatrix4(rp.repere.matrixWorld); else if (zg.position.lengthSq() > 0) plan[0].set(V(0, 0, -1), 0.05).applyMatrix4(zg.matrixWorld);
    for (const mt of [mRac, mAo, mRacIn, mAoIn, vg.material, tubeMat]) mt.clippingPlanes = E.coupeAvant > 0.5 && !(contraste && mt === tubeMat) ? plan : null;   // vue sur le cœur : le tube reste entier (un vrai cylindre)
    rac.visible = E.racine > 0.01; mRac.opacity = mix(0.32, 0.93, E.opaque) * E.racine; mAo.opacity = mix(0.28, 0.93, E.opaque);   // opaque : paroi pleine, vue de l'extérieur
    mRacIn.opacity = 0.92 * E.racine;
    // aorte ouverte : sa partie haute est soulevée et écartée
    ao.visible = vg.visible = E.aorteHaute > 0.5;   // vue du chirurgien : l'aorte au-dessus de la valve est enlevée
    if (o.ventricule === "coeur") vg.visible = false;
    if (contraste && E.racine < 0.5) ao.visible = false;   // paroi malade retirée : plus de morceau de paroi (schéma) en l'air ; l'aorte du modèle reste   // racine posée dans le cœur : c'est le ventricule du modèle qu'on voit
    ao.position.set(E.coupe * 1.2, E.coupe * 3.2, -E.coupe * 0.6); ao.rotation.z = -E.coupe * 0.35;
    if (rp.repere) {   // dans le cœur : l'aorte est soulevée vers le haut et sur le côté de l'image (elle ne cache pas la valve)
      ao.rotation.z = 0; ao.position.set(E.coupe * 2.6, E.coupe * 3.4, -E.coupe * 1).applyQuaternion(rp.repere.quaternion).applyQuaternion(zg.quaternion.clone().invert()); }
    // coronaires : détachées (écartées avec leur bouton de paroi), puis recousues sur le tube
    // la coronaire suit la paroi quand la racine se dilate (avant d'être détachée)
    if (o.coronaires !== false) [coroG, coroD].forEach((g) => { g.position.copy(g.userData.d).multiplyScalar(1.4 * E.coro * (1 - E.coroTube) + (1 - E.coro) * (rParoi(1.9, g.userData.th) - g.userData.r0)); g.userData.pts.visible = E.coroTube > 0.98; g.userData.bouton.visible = E.coro > 0.01; });
    matCor.userData.u.tps.value = h;
    // valve mécanique
    meca.visible = E.meca > 0.01; meca.position.y = 4 * (1 - E.meca) + (E.tubeValve ? 0 : 0);
    const angMeca = 1.25 * sys * E.battre;
    ailettes.forEach(({ piv, s }) => { piv.rotation.z = s * angMeca; });
    // valve biologique
    bio.visible = E.bio > 0.01; bio.position.y = 4 * (1 - E.bio);
    const sav = ouv; ouv = sys; cBio.forEach((g) => g.userData.maj());
    if (bio.visible) contoursBio.forEach((c, k) => { const f = fBio[k], pts = [];
      for (let i = 0; i < NC; i++) { const P = V(0, 0, 0); f(i / (NC - 1), 0, P); pts.push(P); }
      for (let i = 0; i < NC; i++) { const P = V(0, 0, 0); f(1 - i / (NC - 1), 1, P); pts.push(P); }
      c.userData.maj(pts); });
    ouv = sav;
    // tube prothétique
    tube.visible = E.tube > 0.01;
    const chute = E.tubeGlisse ? 5 * (1 - E.tube) : 0;   // le tube entier descend et glisse par-dessus la valve
    if (E.tubeGlisse) { tube.scale.y = 1; tube.position.y = (YH - 0.1) / 2 + 0.05 + chute; } else { tube.scale.y = Math.max(0.01, E.tube); tube.position.y = (YH - 0.1) / 2 * E.tube + 0.05; }
    tubeMat.opacity = contraste ? 0.8 * Math.min(1, E.tube * 3) : E.tube > 0.99 ? 0.97 : 0.9;
    if (matAv) matAv.opacity = 0.42 * Math.min(1, E.tube * 3);   // paroi de devant : la valve se voit à travers, un peu assourdie
    if (E.tubeGlisse && E.meca > 0.01) meca.position.y = chute;
    sutH.visible = E.sutureHaut > 0.01; sutH.children.forEach((s, i) => { s.visible = i / 24 < E.sutureHaut; if (s.material.transparent) s.material.opacity = 1; });
    if (contraste) { glob.material.depthTest = !(E.sangDevant > 0.5); glob.renderOrder = E.sangDevant > 0.5 ? 19 : 2; }
    bordsTube.forEach((c, k) => { c.visible = tube.visible; c.material.opacity = Math.min(1, E.tube * 3); if (!c.visible) return; const ch = E.tubeGlisse ? 5 * (1 - E.tube) : 0, y = (k ? 0.05 + (YH - 0.1) * (E.tubeGlisse ? 1 : E.tube) : 0.05) + ch, pts = [];
      const demi = E.coupeAvant > 0.5 && !contraste;   // tube ouvert devant (côté caméra) : seulement le bord du fond
      let a0 = 0; if (demi) { const fr = V(0, 0, 1).applyQuaternion((rp.repere || zg).quaternion).applyQuaternion(zg.quaternion.clone().invert()); a0 = Math.atan2(fr.z, fr.x) + Math.PI / 2; }
      for (let i = 0; i < 49; i++) { const t = demi ? a0 + i / 48 * Math.PI : i / 48 * Math.PI * 2; pts.push(V(R * 1.17 * Math.cos(t), y, R * 1.17 * Math.sin(t))); }
      c.userData.maj(pts); });
    sut.visible = E.suture > 0.01; sut.children.forEach((s, i) => (s.visible = i / 24 < E.suture));
    // sang : monte pendant la systole (plus vite si la valve est rétrécie), reflue en diastole si la valve fuit
    const valveOK = E.meca > 0.5 || E.bio > 0.5 || E.retire < 0.5;
    const fuite = E.regurg;
    // côté caméra, dans le repère de la racine (les globules de la moitié coupée sont cachés)
    let fx = 0, fz = 1; if (rp.repere) { const w = V(0, 0, 1).applyQuaternion(rp.repere.quaternion).applyQuaternion(zg.quaternion.clone().invert()); fx = w.x; fz = w.z; }
    G.forEach((g, i) => {
      const passage = ouv > 0.15 || E.meca > 0.5 || E.bio > 0.5;
      let v = E.flux * (sys * 7 * (1 + 1.6 * E.calc)) - fuite * (1 - sys) * 3.2;
      if (!passage && g.y > -0.3 && g.y < 2.2 && v > 0) v = 0;
      g.y += v * dt; if (g.y > YH) g.y = -4 + Math.random(); if (g.y < -4) g.y = YH - 0.2;
      const lim = g.y > 0 && g.y < 2.4 ? 0.75 * (E.calc > 0 ? 1 - 0.6 * E.calc : 1) : 0.9;
      const r = g.r * R * lim, vis = (E.coupeAvant < 0.5 || r * (Math.cos(g.a) * fx + Math.sin(g.a) * fz) < 0.4) && E.flux > 0.01 && !(E.coupe > 0.5 && g.y > YS) && valveOK;
      g.q.multiply(q.setFromAxisAngle(M.AY, dt * 2));
      m4.compose(tmp.set(r * Math.cos(g.a), g.y, r * Math.sin(g.a)), g.q, vis ? sc.set(1, 1, 1) : sc.set(0.001, 0.001, 0.001)); glob.setMatrixAt(i, m4);
    });
    glob.instanceMatrix.needsUpdate = true;
  };
  return rp;
}

/* Le cœur autour de la racine (pages valve et racine de l'aorte) : on montre d'abord le cœur entier, puis on zoome
   sur la racine posée à sa place ; le cœur reste visible autour, en transparence.
   z : 0 = cœur entier, 1 = gros plan ; g : 0 = racine vue de l'extérieur, 1 = racine ouverte (geste) */
export function entourage(m, H, o = {}) {   // o.sansPulmonaire : la racine pulmonaire est déjà un schéma (Ross)
  const MAT = H.MAT, CAVS = ["cav_od", "cav_vd", "cav_og", "cav_vg"], AUTRES = ["vcs", "vci", "vp", ...(o.sansPulmonaire ? [] : ["tronc_p"])];
  for (const k of ["sternum", "cotes", "mammaire_g", "peau"]) m.pieces[k].visible = false;
  if (o.sansPulmonaire) m.pieces.tronc_p.visible = false;
  // le cœur reste entier pendant tout le geste (sa vraie silhouette, pointe en bas à gauche) : atténué, jamais découpé ni effacé
  return (z, g = 0) => {
    const oc = mix(0.92, mix(0.6, 0.34, g), z);   // fond calme autour de la valve
    CAVS.forEach((k) => { M.verre(MAT[k], oc); MAT[k].depthWrite = true; });   // une seule épaisseur visible : contour net, pas de tache floue
    AUTRES.forEach((k) => M.verre(MAT[k], mix(0.95, 0.45, z)));
    M.verre(MAT.aorte, mix(0.95, mix(0.4, 0.16, g), z));   // l'aorte reste à sa place, assez claire pour voir la racine dedans
    for (const k of ["valve_p", "mitrale", "tricuspide"]) m.pieces[k].visible = z < 0.6;
    m.pieces.valve_ao.visible = z < 0.05;
    for (const k of ["iva", "cx", "cd"]) m.pieces[k].visible = true;
    if (o.sansPulmonaire) m.pieces.tronc_p.visible = false;   // (la page peut tout réafficher avant)   // les vraies coronaires, plaquées sur le cœur ; le schéma les rejoint depuis les sinus
  };
}
// les noms du cœur entier, par petits groupes (jamais tous à la fois) ; o.gros = [de, a] : au gros plan, on renomme le ventricule gauche et l'artère pulmonaire, là où ils sont découpés
export function nomsCoeur(H, rp, fin = 10.4, o = {}) {
  const R = H.R, l = [
    { h: "Aorte", de: 0.5, a: 2.6, pt: () => R("aorte_asc").add(V(-0.3, 0.8, 0.6)) },
    { h: "Artère<small>pulmonaire</small>", de: 0.5, a: 2.6, pt: () => R("tronc_p").add(V(0.3, 0.6, 1.2)) },
    { h: "Ventricule<small>droit</small>", de: 2.6, a: 4.4, pt: () => R("cav_vd").add(V(-0.5, -1.5, 2.5)) },
    { h: "Ventricule<small>gauche</small>", de: 2.6, a: 4.4, pt: () => R("cav_vg").add(V(2.2, -1.5, 1.5)) },
    { h: "Oreillette<small>droite</small>", de: 4.4, a: 6, pt: () => R("cav_od").add(V(-1.5, 0, 2)) },
    { h: "Oreillette<small>gauche</small>", de: 4.4, a: 6, pt: () => R("cav_og").add(V(2.2, 1.2, 0)) },
  ];
  if (o.coronaires !== false) l.push({ h: "Coronaires", c: o.cCoro, de: 6, a: o.finCoro || fin, pt: () => rp.local(rp.ostium(rp.TH[2]).add(V(1.6, -1, 0))) });
  if (o.gros) l.push(
    { h: "Ventricule<small>gauche</small>", de: o.gros[0], a: o.gros[1], pt: () => R("valve_ao").add(V(3, -1, 0)) },
    { h: "Artère<small>pulmonaire</small>", de: o.gros[0], a: o.gros[1], pt: () => R("valve_p").add(V(0, 0.6, 0.4)) });
  return l;
}
