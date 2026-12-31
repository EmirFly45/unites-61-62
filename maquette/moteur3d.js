/* Moteur commun des maquettes 3D (même rendu, mêmes noms, mêmes sous-titres partout).
   Une page donne : titre, scènes (textes du livret), modèle d'anatomie, matériaux, caméras, noms, et une fonction maj(t, dt). */
import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
export { THREE };

export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lisse = (a, b, t) => { const s = clamp((t - a) / (b - a)); return s * s * (3 - 2 * s); };
export const mix = (a, b, s) => a + (b - a) * s;
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const AY = V(0, 1, 0);
// fenêtre : 0 avant a, monte jusqu'à 1, reste à 1, redescend à 0 après b
export const fenetre = (a, b, t, f = 0.5) => lisse(a, a + f, t) * (1 - lisse(b - f, b, t));

// ---------- page ----------
function html(o) {
  document.body.innerHTML = `<div id="cadre"><canvas id="c"></canvas><div id="flash"></div><svg id="traits"></svg><div id="barre"></div>
  <div id="bandeau"><b>${o.titre}</b><span>${o.sousTitre}</span></div><div id="phase"></div>
  <button id="play" type="button" aria-label="Lancer la vidéo" hidden>▶</button>
  <div id="charge">Chargement de l'anatomie 3D…</div></div>
  <div id="dessous"><div id="soustitre"></div><div id="pied"><div id="mention">${o.mention}</div><button id="voix" type="button">🔊 voix</button></div></div>`;   // le texte sous l'image, pas dessus
}

// ---------- matériaux ----------
const BRUIT = `
float h3(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){return .5*vn(p)+.25*vn(p*2.03)+.125*vn(p*4.1)+.0625*vn(p*8.3);}

`;
// plan de coupe commun (amputation, ouverture d'un organe) : on jette ce qui est du côté positif
export const uCoupe = { value: new THREE.Vector4(0, 0, 0, 1e5) };
export const uRetrait = { value: new THREE.Vector3(0, -1e5, 0) };   // (force 0..1, niveau y, limite x) : on retire ce qui est sous y et du côté x < limite
function injecter(mat, { vert = "", frag = "", uniforms = {}, couleur = "" }) {
  const avant = mat.onBeforeCompile;
  mat.onBeforeCompile = (sh, r) => {
    if (avant) avant(sh, r);
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\n" + vert)
      .replace("#include <begin_vertex>", "#include <begin_vertex>\n" + (vert.includes("vW") ? " vW = (modelMatrix*vec4(transformed,1.)).xyz;" : "") + (vert.includes("vD") ? " vD = dist;" : "") + (vert.includes("vTe") ? " vTe = terr;" : ""));
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\n" + frag)
      .replace("#include <color_fragment>", "#include <color_fragment>\n" + couleur);
  };
  const cle = Math.random().toString(36); mat.customProgramCacheKey = () => cle;   // chaque matériau garde son programme (uniforms propres)
  return mat;
}
const VW = "varying vec3 vW;";
const COUPE = `uniform vec4 coupe; uniform vec3 retrait; ${VW}`;
const COUPE_F = ` if (dot(vW, coupe.xyz) > coupe.w) discard;
 { float rr = retrait.x * step(vW.y, retrait.y) * step(vW.x, retrait.z); if (rr > 0.99) discard; diffuseColor.a *= 1.0 - rr; }`;
export function coupable(mat) { return injecter(mat, { vert: VW, frag: COUPE, uniforms: { coupe: uCoupe, retrait: uRetrait }, couleur: COUPE_F }); }
// muscle (cœur, paroi) : fibres et petites marbrures de graisse
export function muscle(mat, echelle = 1.6) {
  return injecter(mat, { vert: VW, frag: COUPE + BRUIT, uniforms: { coupe: uCoupe, retrait: uRetrait }, couleur: COUPE_F + `
     float g = fbm(vW*${echelle.toFixed(2)}); float f = vn(vec3(vW.x*2.5, vW.y*9.0, vW.z*2.5));
     diffuseColor.rgb *= 0.8 + 0.32*g + 0.1*f;
     diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.86,0.66,0.42), 0.16*smoothstep(0.6,0.95,fbm(vW*0.9)));` });
}
// peau en verre : le corps en transparence (bords plus marqués)
export function peauVerre(opts = {}) {
  const u = { k: { value: 1 }, coupe: uCoupe, retrait: uRetrait, teinte: { value: new THREE.Color(opts.teinte || "#f7ebe0") }, bord: { value: new THREE.Color(opts.bord || "#cdae9e") },
    // zone de nécrose (amputation) : sous le niveau y, du côté x < xmax
    necro: { value: 0 }, necroY: { value: -1e5 }, necroX: { value: 0 } };
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: u,
    vertexShader: `varying vec3 n; varying vec3 v; varying vec3 vW; void main(){ vec4 p = modelViewMatrix*vec4(position,1.); vW = (modelMatrix*vec4(position,1.)).xyz; n = normalize(normalMatrix*normal); v = normalize(-p.xyz); gl_Position = projectionMatrix*p; }`,
    fragmentShader: `uniform float k; uniform vec4 coupe; uniform vec3 retrait; uniform vec3 teinte; uniform vec3 bord; uniform float necro; uniform float necroY; uniform float necroX; varying vec3 n; varying vec3 v; varying vec3 vW;
      ${BRUIT}
      void main(){ if (dot(vW, coupe.xyz) > coupe.w) discard; float d = abs(dot(normalize(n),normalize(v))); float f = pow(1.-d, 1.7);
        vec3 c = mix(teinte, bord, f); float a = k*(0.10 + 0.62*f);
        float z = necro * smoothstep(necroY + 3.0, necroY - 3.0, vW.y) * step(vW.x, necroX);
        vec3 noir = mix(vec3(0.13,0.08,0.06), vec3(0.47,0.27,0.16), smoothstep(0.3,0.75,fbm(vW*1.3)));
        c = mix(c, noir, z); a = mix(a, 0.9, z);
        float rr = retrait.x * step(vW.y, retrait.y) * step(vW.x, retrait.z); if (rr > 0.99) discard; a *= 1.0 - rr;
        gl_FragColor = vec4(c, a); }`,
  });
  Object.defineProperty(m, "opacity", { get() { return u.k.value; }, set(x) { u.k.value = x; } });
  return m;
}
export function os(opts = {}) {
  return coupable(new THREE.MeshPhysicalMaterial({ color: opts.couleur || "#d9d3c4", roughness: 0.45, clearcoat: 0.4, transparent: true, opacity: opts.opacite ?? 0.35, depthWrite: false }));
}
// artère vivante : couleur du sang, ondes qui avancent dans le sens du sang (attribut dist, en cm),
// zone bouchée [bloc0, bloc1] (plaque ou caillot), et artère pâle (sans sang) après la zone bouchée.
export function artere(couleur = "#d8332a", opts = {}) {
  const u = { tps: { value: 0 }, flux: { value: 1 }, vitesse: { value: opts.vitesse || 9 }, front: { value: 1e4 },
    bloc0: { value: 1e4 }, bloc1: { value: 1e4 }, bloque: { value: 0 }, pale: { value: 0 }, masque: { value: 0 }, coupe: uCoupe, retrait: uRetrait,
    couleurBloc: { value: new THREE.Color(opts.couleurBloc || "#e8c25a") }, couleurVide: { value: new THREE.Color(opts.couleurVide || "#cfb7b2") } };
  const m = injecter(new THREE.MeshPhysicalMaterial({ color: couleur, roughness: 0.28, clearcoat: 0.9, clearcoatRoughness: 0.15, emissive: opts.emissive || "#3a0806", transparent: true }), {
    vert: "attribute float dist; varying float vD; " + VW,
    frag: `uniform float tps; uniform float flux; uniform float vitesse; uniform float front; uniform float bloc0; uniform float bloc1; uniform float bloque; uniform float pale; uniform float masque;
           uniform vec3 couleurBloc; uniform vec3 couleurVide; varying float vD; ` + COUPE,
    uniforms: u,
    couleur: COUPE_F + `
      float onde = smoothstep(0.75, 1.0, fract((vD - tps*vitesse)/6.0));
      diffuseColor.rgb *= 1.0 + 0.55*flux*onde*(1.0 - pale*step(bloc0, vD));
      float dansBloc = bloque * step(bloc0, vD) * step(vD, bloc1);
      float apres = pale * step(bloc1, vD);
      float vide = max(apres, smoothstep(front - 0.4, front, vD));
      diffuseColor.rgb = mix(diffuseColor.rgb, couleurVide, vide*0.85);
      diffuseColor.rgb = mix(diffuseColor.rgb, couleurBloc, dansBloc);
      diffuseColor.a *= 1.0 - masque * step(bloc0, vD) * step(vD, bloc1);`,
  });
  m.userData.u = u; return m;
}
export function verre(m, o) { m.opacity = o; m.transparent = true; m.depthWrite = o > 0.97; }

// ---------- objets utiles ----------
// tube le long d'une courbe, recalculé quand on change la portion visible (0..1)
export function tubeCourbe(courbe, rayon, mat, n = 160, radial = 12) {
  const m = new THREE.Mesh(new THREE.BufferGeometry(), mat); let der = -1, derR = rayon;
  m.userData.regler = (u0, u1 = null, r = derR) => {
    const a = u1 === null ? 0 : u0, b = u1 === null ? u0 : u1;
    const cle = a * 1000 + b; if (Math.abs(cle - der) < 1e-4 && r === derR) return; der = cle; derR = r;
    m.visible = b - a > 0.002; if (!m.visible) return;
    const pts = []; const k = Math.max(4, Math.round(n * (b - a)));
    for (let i = 0; i <= k; i++) pts.push(courbe.getPointAt(mix(a, b, i / k)));
    m.geometry.dispose(); const c = new THREE.CatmullRomCurve3(pts), g = new THREE.TubeGeometry(c, k * 2, r, radial, false), L = c.getLength(), uv = g.attributes.uv, d = new Float32Array(uv.count);
    for (let i = 0; i < uv.count; i++) d[i] = (m.userData.d0 || 0) + uv.getX(i) * L; g.setAttribute("dist", new THREE.BufferAttribute(d, 1)); m.geometry = g;
  };
  m.userData.regler(1); return m;
}
// globules rouges (biconcaves) qui avancent le long d'une ou plusieurs courbes
export function geoGlobule(t = 0.3) {
  const prof = [];
  for (let i = 0; i <= 14; i++) { const r = i / 14; prof.push(new THREE.Vector2(r * 0.999, 0.5 * Math.sqrt(Math.max(0, 1 - r * r)) * (0.21 + 2 * r * r - 1.12 * r ** 4))); }
  for (let i = 13; i >= 0; i--) prof.push(new THREE.Vector2(prof[i].x, -prof[i].y));
  const g = new THREE.LatheGeometry(prof, 20); g.scale(t, t, t); return g;
}
export function courant(courbes, { n = 60, taille = 0.3, rayon = 0.3, vitesse = 6, couleur = "#b5121b", couleurs = null } = {}) {
  courbes = [].concat(courbes);
  const mat = new THREE.MeshPhysicalMaterial({ color: "#ffffff", roughness: 0.3, clearcoat: 0.8, sheen: 0.8, sheenColor: new THREE.Color("#ff6a6a") });
  const im = new THREE.InstancedMesh(geoGlobule(taille), mat, n);
  const L = courbes.map((c) => c.getLength());
  const P = Array.from({ length: n }, (_, i) => ({ c: i % courbes.length, s: Math.random(), a: Math.random() * 6.28, r: Math.sqrt(Math.random()) * rayon,
    q: new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.random() * 6, Math.random() * 6, 0)) }));
  const m4 = new THREE.Matrix4(), v = V(0, 0, 0), un = V(1, 1, 1), rien = V(0, 0, 0), tg = V(0, 0, 0), a1 = V(0, 0, 0), a2 = V(0, 0, 0), col = new THREE.Color();
  P.forEach((p, i) => { col.set(couleurs ? couleurs(0, p.c) : couleur); im.setColorAt(i, col); });
  im.userData = { vitesse, actif: 1, debut: 0, fin: 1,
    maj(dt) {
      P.forEach((p, i) => {
        const c = courbes[p.c]; p.s += dt * im.userData.vitesse / L[p.c]; if (p.s > 1) p.s -= 1;
        const s = p.s, vis = im.userData.actif > 0.01 && s >= im.userData.debut && s <= im.userData.fin;
        c.getPointAt(s, v); c.getTangentAt(s, tg);
        a1.set(0, 1, 0).cross(tg); if (a1.lengthSq() < 1e-4) a1.set(1, 0, 0).cross(tg); a1.normalize(); a2.copy(tg).cross(a1);
        v.addScaledVector(a1, Math.cos(p.a) * p.r).addScaledVector(a2, Math.sin(p.a) * p.r);
        m4.compose(v, p.q, vis ? un : rien); im.setMatrixAt(i, m4);
        if (couleurs) { col.set(couleurs(s, p.c)); im.setColorAt(i, col); }
      });
      im.instanceMatrix.needsUpdate = true; if (couleurs && im.instanceColor) im.instanceColor.needsUpdate = true;
    } };
  return im;
}
// flèche jaune
export function fleche(taille = 1, couleur = "#ffd400") {
  const mat = new THREE.MeshPhysicalMaterial({ color: couleur, emissive: "#5a4500", roughness: 0.4, clearcoat: 1 });
  const g = new THREE.Group(); const c = new THREE.Mesh(new THREE.CylinderGeometry(0.11 * taille, 0.11 * taille, 0.7 * taille, 12), mat); c.position.y = -0.35 * taille;
  const p = new THREE.Mesh(new THREE.ConeGeometry(0.26 * taille, 0.5 * taille, 16), mat); p.position.y = 0.2 * taille; g.add(c, p); return g;
}
// points d'une courbe (tableau de [x,y,z]) -> courbe lisse
export const courbe = (pts) => new THREE.CatmullRomCurve3(pts.map((p) => (p.isVector3 ? p.clone() : V(...p))), false, "centripetal");
export function texture(fond, couleurs, n, taille, fibres) {
  const c = document.createElement("canvas"); c.width = c.height = 512; const x = c.getContext("2d");
  x.fillStyle = fond; x.fillRect(0, 0, 512, 512);
  for (let i = 0; i < n; i++) {
    x.globalAlpha = 0.15 + Math.random() * 0.35; x.fillStyle = x.strokeStyle = couleurs[i % couleurs.length];
    if (fibres) { x.lineWidth = 1 + Math.random() * 2; const y = Math.random() * 512; x.beginPath(); x.moveTo(0, y); for (let k = 1; k <= 8; k++) x.lineTo(k * 64, y + Math.sin(k + i) * 5); x.stroke(); }
    else { x.beginPath(); x.ellipse(Math.random() * 512, Math.random() * 512, taille * (0.5 + Math.random()), taille * (0.4 + Math.random() * 0.6), Math.random() * 3, 0, 7); x.fill(); }
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t;
}
// tissu de prothèse vasculaire (tube tissé blanc, plissé)
export function matProthese() {
  const c = document.createElement("canvas"); c.width = 64; c.height = 256; const x = c.getContext("2d");
  x.fillStyle = "#f4f1ea"; x.fillRect(0, 0, 64, 256);
  for (let y = 0; y < 256; y += 16) { const g = x.createLinearGradient(0, y, 0, y + 16); g.addColorStop(0, "#f8f6f0"); g.addColorStop(0.5, "#cfc9bd"); g.addColorStop(1, "#f8f6f0"); x.fillStyle = g; x.fillRect(0, y, 64, 16); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  const tb = t.clone(); t.repeat.set(1, 30); tb.repeat.set(1, 30);
  return new THREE.MeshPhysicalMaterial({ map: t, bumpMap: tb, bumpScale: 3, color: "#e9edf5", roughness: 0.75, sheen: 0.6, sheenColor: new THREE.Color("#ffffff"), side: THREE.DoubleSide });
}
export const matMetal = () => new THREE.MeshPhysicalMaterial({ color: "#8d98a6", metalness: 1, roughness: 0.25 });

// ---------- la maquette ----------
export function creer(o) {
  html(o);
  const SCENES = o.scenes, DUREE = o.duree;
  const canvas = document.getElementById("c"), cadre = document.getElementById("cadre");
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0; renderer.localClippingEnabled = true;
  const scene = new THREE.Scene();
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.9;
  const camera = new THREE.PerspectiveCamera(o.fov || 32, 9 / 16, 0.05, 900);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7d86, 1.3));
  const cle = new THREE.DirectionalLight(0xfff6ee, 2.0); cle.position.set(-15, 35, 45); scene.add(cle);
  const contre = new THREE.DirectionalLight(0xe6e8ff, 0.9); contre.position.set(25, 5, -30); scene.add(contre);
  const m = { THREE, scene, camera, renderer, cadre, pieces: {}, INFO: null, t: 0, pret: false, maj: () => {}, apresChargement: () => {} };

  // chargement d'un ou plusieurs modèles (../modeles3d/<nom>.json/.bin)
  m.charger = async (url, materiaux, ordre = {}) => {
    const [ent, bin] = await Promise.all([fetch(url + ".json").then((r) => r.json()), fetch(url + ".bin").then((r) => r.arrayBuffer())]);
    for (const g of ent.groupes) {
      const q = new Int16Array(bin, g.pos, g.sommets * 3), p = new Float32Array(q.length);
      for (let i = 0; i < q.length; i++) p[i] = q[i] / 100;
      const idx = g.idx32 ? new Uint32Array(bin, g.idx, g.triangles * 3) : new Uint16Array(bin, g.idx, g.triangles * 3);
      const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(p, 3)); geo.setIndex(new THREE.BufferAttribute(idx, 1));
      const f = new Float32Array(g.sommets);
      if (g.dist !== undefined) { const d = new Uint16Array(bin, g.dist, g.sommets); for (let i = 0; i < f.length; i++) f[i] = d[i] / 100; }
      geo.setAttribute("dist", new THREE.BufferAttribute(f, 1));
      if (g.terr !== undefined) { const d = new Uint16Array(bin, g.terr, g.sommets), tf = new Float32Array(g.sommets); for (let i = 0; i < tf.length; i++) tf[i] = d[i]; geo.setAttribute("terr", new THREE.BufferAttribute(tf, 1)); }
      geo.computeVertexNormals(); geo.computeBoundingBox();
      const mat = materiaux[g.nom] || new THREE.MeshPhysicalMaterial({ color: "#aaa", transparent: true });
      const me = new THREE.Mesh(geo, mat); me.renderOrder = ordre[g.nom] || 0; me.name = g.nom; scene.add(me); m.pieces[g.nom] = me;
    }
    m.INFO = m.INFO ? Object.assign(m.INFO, ent) : ent; return ent;
  };
  m.chemin = (nom) => m.INFO.chemins[nom].map((a) => V(...a));
  m.repere = (nom) => V(...m.INFO.reperes[nom].centre);
  m.centre = (nom) => V(...m.INFO.groupesInfo[nom].centre);
  // point du maillage d'un groupe le plus proche d'un point donné (pour poser un nom sur le bon vaisseau)
  m.surPiece = (nom, filtre = () => true, vers = null) => {
    const p = m.pieces[nom].geometry.attributes.position, d = m.pieces[nom].geometry.attributes.dist, v = V(0, 0, 0); let best = null, bd = 1e9;
    const cible = vers || camera.position;
    for (let i = 0; i < p.count; i += 2) { v.fromBufferAttribute(p, i); if (!filtre(v, d.getX(i))) continue; const q = v.distanceToSquared(cible); if (q < bd) { bd = q; best = v.clone(); } }
    return best || m.centre(nom);
  };

  // ---------- caméra : images clés [t, position, cible] ----------
  m.CAM = [];
  m.cam = (t) => {
    const C = m.CAM; if (!C.length) return; let i = 0; while (i < C.length - 2 && t > C[i + 1][0]) i++;
    const [ta, pa, la] = C[i], [tb, pb, lb] = C[i + 1] || C[i], s = lisse(ta, tb, t);
    const P = typeof pa === "function" ? pa() : pa, Q = typeof pb === "function" ? pb() : pb, A = typeof la === "function" ? la() : la, B = typeof lb === "function" ? lb() : lb;
    const T = A.map((v, k) => mix(v, B[k], s)), r = o.recul || 1;   // recul : un peu plus loin, pour laisser les bords libres pour les noms
    camera.position.set(...P.map((v, k) => T[k] + (mix(v, Q[k], s) - T[k]) * r)); camera.lookAt(...T);
  };

  // ---------- noms ----------
  const traits = document.getElementById("traits"); m.ETIQ = [];
  m.noms = (liste) => {
    m.ETIQ = liste.map((x) => { const d = document.createElement("div"); d.className = "etiq"; d.innerHTML = x.h;
      if (x.c) { d.style.border = `3px solid ${x.c}`; d.style.boxShadow = "0 0 0 2px #fff, 0 3px 10px rgba(0,0,0,.35)"; } cadre.appendChild(d); return Object.assign(x, { d }); });
  };
  if (o.bords) cadre.classList.add("bords");   // noms plus compacts quand ils vont au bord
  let hautNoms = 140;   // les noms restent sous l'étape (badge violet), même quand le titre tient sur deux lignes
  function etiquettes(t) {
    const W = cadre.clientWidth, H = cadre.clientHeight; let svg = "";
    const ph = document.getElementById("phase"); if (ph) hautNoms = ph.offsetTop + ph.offsetHeight + 24;
    for (const x of m.ETIQ) {
      let on = m.pret && t > x.de && t < x.a && (!x.si || x.si(t));
      const p = on ? x.pt(t) : null; if (!p) on = false;
      let X, Y;
      if (on && x.ecran) { [X, Y] = [x.ecran[0] * W, x.ecran[1] * H]; }
      else if (on) { const v = p.clone().project(camera); X = (v.x + 1) / 2 * W; Y = (1 - v.y) / 2 * H;
        // un nom ne s'affiche que si son trait pointe sur quelque chose de visible à l'écran : repère hors de l'image (ou sous le titre) = pas de nom
        if (v.z > 1 || X < 8 || X > W - 8 || Y > H - 8 || Y < hautNoms - 30) on = false; }
      // apparition sur le temps de l'animation (pas une transition CSS) : même rendu en lecture, en pause et sur une capture ;
      // un nom qui s'en va disparaît tout de suite : il ne traîne pas sous le suivant
      x.d.style.transition = "none"; x.d.style.opacity = on ? clamp((t - x.de) / 0.35, 0, 1) : 0; if (!on) continue;
      let lx = clamp(X + (x.dx || 0), 100, W - 100), ly = clamp(Y + (x.dy || 0), Math.max(140, hautNoms), H * 0.9);   // le texte est sous l'image : les noms peuvent descendre
      if (x.place) { lx = x.place[0] * W; ly = x.place[1] * H; }   // nom posé dans une zone libre de l'image, relié par un trait
      else if (o.bords && !x.ecran) {   // option : les noms vont au bord gauche ou droit, jamais sur l'anatomie du milieu
        const pl = Array.isArray(o.bords) ? o.bords[m.ETIQ.indexOf(x)] : null;   // place trouvée par outils/placer_noms.js
        const cote = x.cote || (pl && pl[0]), yy = x.y ?? (pl && pl[1]);
        const auto = o.bords === "auto";   // auto : le nom va au bord le plus proche de son repère, à sa hauteur (trait court)
        const w = x.d.offsetWidth, g = cote ? cote === "g" : auto ? X < W / 2 : (x.dx || 0) < 0;
        lx = g ? 6 + w / 2 : W - 6 - w / 2; x.g = g;
        if (auto && yy == null) ly = clamp(Y + (x.dy || 0) * 0.3, Math.max(140, hautNoms), H * 0.9);
        if (yy != null) ly = yy * H;   // hauteur choisie dans une zone vide
        if (pl && pl[0] === "p" && !x.cote) { lx = pl[1] * W; ly = pl[2] * H; x.g = null; }   // zone libre ailleurs que sur les bords
      }
      x.ly = ly; x.lx = lx; x.on = true;
    }
    {   // deux noms ne se touchent jamais (même colonne ou noms larges des deux côtés) : chacun descend sous ceux qui sont déjà posés, ou remonte s'il sort du bas
      const ok = [], bas = H * 0.94;
      const tape = (a, b) => Math.abs(a.lx - b.lx) < (a.d.offsetWidth + b.d.offsetWidth) / 2 + 4 && Math.abs(a.ly - b.ly) < (a.d.offsetHeight + b.d.offsetHeight) / 2 + 5;
      for (const x of m.ETIQ.filter((x) => x.on && !x.ecran).sort((a, b) => a.ly - b.ly)) {
        const y0 = x.ly;
        for (let n = 0; n < 20; n++) { const q = ok.find((b) => tape(x, b)); if (!q) break; x.ly = q.ly + (q.d.offsetHeight + x.d.offsetHeight) / 2 + 6; }
        if (x.ly + x.d.offsetHeight / 2 > bas) {   // trop bas : on essaie au-dessus
          x.ly = y0; for (let n = 0; n < 20; n++) { const q = ok.find((b) => tape(x, b)); if (!q) break; x.ly = q.ly - (q.d.offsetHeight + x.d.offsetHeight) / 2 - 6; }
          if (x.ly - x.d.offsetHeight / 2 < hautNoms - 20 || ok.some((b) => tape(x, b))) { x.on = false; x.d.style.opacity = 0; continue; }   // pas de place : le nom attend
        }
        ok.push(x);
      }
    }
    for (const x of m.ETIQ) {
      if (!x.on) continue; x.on = false;
      const p = x.pt(t); let X, Y;
      if (x.ecran) { [X, Y] = [x.ecran[0] * W, x.ecran[1] * H]; }
      else { const v = p.clone().project(camera); X = (v.x + 1) / 2 * W; Y = (1 - v.y) / 2 * H; }
      const lx = x.lx, ly = x.ly;
      x.d.style.left = lx + "px"; x.d.style.top = ly + "px";
      const k = x.c || "#222";
      if (!x.ecran && !x.sansTrait) svg += `<line x1="${X}" y1="${Y}" x2="${lx}" y2="${ly}" stroke="#fff" stroke-width="4"/><line x1="${X}" y1="${Y}" x2="${lx}" y2="${ly}" stroke="${k}" stroke-width="${x.c ? 3 : 1.8}"/><circle cx="${X}" cy="${Y}" r="4.5" fill="#fff" stroke="${k}" stroke-width="2"/>`;
      if (x.cercle) svg += `<circle cx="${X}" cy="${Y}" r="${x.cercle === true ? 26 : x.cercle}" fill="none" stroke="#ffd400" stroke-width="4" stroke-dasharray="9 6"/>`;
    }
    traits.innerHTML = svg;
  }

  // ---------- sous-titres mot par mot + voix ----------
  const sous = document.getElementById("soustitre"), phase = document.getElementById("phase"), barre = document.getElementById("barre");
  barre.innerHTML = SCENES.map(() => "<i><b></b></i>").join("");
  let sceneAffichee = -1, mots = [];
  function sousTitres(t) {
    const i = SCENES.findIndex((s) => t >= s.t && t < s.fin), k = i < 0 ? SCENES.length - 1 : i;
    if (k !== sceneAffichee) {
      sceneAffichee = k; const s = SCENES[k];
      sous.innerHTML = '<span class="boite">' + s.texte.split(" ").map((w) => `<span class="mot">${w}</span>`).join(" ") + (s.aValider ? '<span class="avalider">précision à valider par l\'équipe</span>' : "") + "</span>";
      mots = [...sous.querySelectorAll(".mot")]; phase.textContent = s.phase; phase.dataset.v = s.phase === "Résultat" ? 1 : 0; parler(s.texte);
    }
    const s = SCENES[k], n = mots.length, lue = Math.min(s.fin - s.t - 0.6, n * 0.36), cur = Math.floor((t - s.t) / lue * n);
    mots.forEach((w, j) => { w.classList.toggle("dit", j < cur); w.classList.toggle("actuel", j === cur); });
    [...barre.children].forEach((c, j) => { c.firstChild.style.width = (j < k ? 100 : j > k ? 0 : clamp((t - s.t) / (s.fin - s.t)) * 100) + "%"; });
  }
  let voixOn = true; const btnVoix = document.getElementById("voix");
  btnVoix.onclick = (ev) => { ev.stopPropagation(); voixOn = !voixOn; btnVoix.textContent = voixOn ? "🔊 voix" : "🔇 voix"; if (!voixOn) speechSynthesis.cancel(); };
  function parler(txt) {
    if (!voixOn || !enLecture || !("speechSynthesis" in window)) return;
    speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(txt.replace(/\(|\)/g, ","));
    u.lang = "fr-FR"; u.rate = 1.08; const v = speechSynthesis.getVoices().find((x) => x.lang && x.lang.startsWith("fr")); if (v) u.voice = v;
    speechSynthesis.speak(u);
  }

  // ---------- boucle ----------
  let enLecture = false, avant = performance.now(), VUE = null;
  const play = document.getElementById("play"), flash = document.getElementById("flash");
  m.flashs = o.flashs || [];
  function lancer() { if (!m.pret) return; if (m.t >= DUREE) m.t = 0; enLecture = true; play.hidden = true; sceneAffichee = -1; }
  play.onclick = (ev) => { ev.stopPropagation(); lancer(); };
  cadre.onclick = () => { if (enLecture) { enLecture = false; play.hidden = false; play.textContent = "▶"; speechSynthesis.cancel(); } else lancer(); };
  // ombres de contact (occlusion ambiante GTAO, modules three.js 0.170) : seulement si la page le demande (o.ao).
  // On rend l'image comme d'habitude, puis on multiplie seulement l'ombre par-dessus : les couleurs ne changent pas.
  let ombre = null;
  if (o.ao && !location.search.includes("sansao")) {
    Promise.all([import("three/addons/postprocessing/GTAOPass.js"), import("three/addons/postprocessing/Pass.js")])
      .then(([{ GTAOPass }, { FullScreenQuad }]) => {
        const ao = new GTAOPass(scene, camera, 2, 2); ao.output = GTAOPass.OUTPUT.Off;
        ao.updateGtaoMaterial(Object.assign({ radius: 1.6, distanceExponent: 1.4, thickness: 1.2, scale: 1.1, samples: 12 }, o.ao.gtao || {}));
        ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 12 });
        // le corps en verre, les os et ce qui est presque transparent ne font pas d'ombre (sinon tout s'assombrit)
        const base = ao.overrideVisibility.bind(ao);
        ao.overrideVisibility = () => { base(); scene.traverse((x) => { const mt = x.material; if (x.isMesh && mt && (mt.isShaderMaterial || (mt.transparent && mt.opacity < 0.9) || x.userData.sansOmbre)) x.visible = false; }); };
        const quad = new FullScreenQuad(new THREE.ShaderMaterial({
          uniforms: { tAO: { value: ao.pdRenderTarget.texture }, k: { value: o.ao.force ?? 0.9 } },
          vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }",
          fragmentShader: "uniform sampler2D tAO; uniform float k; varying vec2 vUv; void main(){ gl_FragColor = vec4(mix(vec3(1.), texture2D(tAO, vUv).rgb, k), 1.); }",
          transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
          blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }));
        ombre = { ao, quad,
          rendre() { const ac = renderer.autoClear; ao.render(renderer, null, null); renderer.setRenderTarget(null); renderer.autoClear = false; quad.render(renderer); renderer.autoClear = ac; } };
        taille();
      }).catch((e) => console.warn("Ombres de contact indisponibles :", e));
  }
  function taille() { const w = cadre.clientWidth, h = cadre.clientHeight; renderer.setSize(w, h, false); camera.aspect = w / h;
    camera.setViewOffset(w, h, 0, -Math.round(h * 0.12), w, h);   // le texte est sous l'image : on redescend la scène (elle était montée pour lui laisser la place)
    camera.updateProjectionMatrix();
    if (ombre) { const pr = renderer.getPixelRatio(); ombre.ao.setSize(Math.round(w * pr), Math.round(h * pr)); }
    const b = document.getElementById("bandeau"); if (b) phase.style.top = (b.offsetTop + b.offsetHeight + 6) + "px"; }   // l'étape juste sous le titre, même sur deux lignes
  addEventListener("resize", taille); taille();
  let horloge = 0;
  function image(maintenant) {
    const dt = Math.min(0.2, (maintenant - avant) / 1000); avant = maintenant;
    if (enLecture) { m.t += dt; if (m.t >= DUREE) { m.t = DUREE; enLecture = false; play.hidden = false; play.textContent = "↻"; } }
    horloge += dt;
    if (m.pret) {
      const t = m.t;
      let fl = 0; for (const c of m.flashs) fl = Math.max(fl, 1 - Math.abs(t - c) / 0.35);
      flash.style.opacity = clamp(fl) * 0.85;
      m.cam(t);
      m.maj(t, enLecture ? dt : 0, horloge);
      if (VUE) { camera.position.set(...VUE[0]); camera.lookAt(...VUE[1]); }
      camera.updateMatrixWorld();
      sousTitres(t); etiquettes(t);
    }
    renderer.render(scene, camera); if (ombre && m.pret) ombre.rendre();
    // vignette : petite vue d'ensemble dans un coin (ex. le cœur entier pendant un gros plan)
    const vg = m.vignette;
    if (vg && m.pret && vg.on(m.t)) {
      const W = cadre.clientWidth, Hc = cadre.clientHeight, w = Math.round(W * (vg.l || 0.3)), h = Math.round(w * (vg.ratio || 1.3)), x = Math.round(W * (vg.x ?? 0.03)), y = Math.round(Hc * (vg.y ?? 0.16));
      if (!vg.cam2) vg.cam2 = new THREE.PerspectiveCamera(30, 1, 0.05, 900);
      const [p, c] = vg.vue(m.t); vg.cam2.aspect = w / h; vg.cam2.updateProjectionMatrix(); vg.cam2.position.copy(p); vg.cam2.lookAt(c); vg.cam2.updateMatrixWorld();
      vg.avant(); renderer.setScissorTest(true); renderer.setScissor(x, Hc - y - h, w, h); renderer.setViewport(x, Hc - y - h, w, h);
      renderer.setClearColor(0xf4f1f3, 0.94); renderer.clear(); renderer.render(scene, vg.cam2);
      renderer.setScissorTest(false); renderer.setViewport(0, 0, W, Hc); renderer.setClearColor(0x000000, 0); vg.apres();
      if (!vg.cadre) { vg.cadre = document.createElement("div"); vg.cadre.className = "vignette"; vg.cadre.innerHTML = `<span>${vg.titre || "Vue d'ensemble"}</span>`; cadre.appendChild(vg.cadre); }
      Object.assign(vg.cadre.style, { display: "block", left: x + "px", top: y + "px", width: w + "px", height: h + "px" });
    } else if (vg && vg.cadre) vg.cadre.style.display = "none";
    if (m.apresRendu) m.apresRendu(m.t);
    requestAnimationFrame(image);
  }
  window.maquette = { aller: (x) => { m.t = x; sceneAffichee = -1; }, pas: () => { const r = window.requestAnimationFrame; window.requestAnimationFrame = () => 0; image(performance.now()); window.requestAnimationFrame = r; },
    vue: (p, c) => { VUE = p ? [p, c] : null; }, recul: (r) => { o.recul = r; }, info: () => m.INFO, m };
  m.demarrer = (promesse) => {
    requestAnimationFrame(image);
    promesse.then(() => { m.apresChargement(); m.pret = true; document.getElementById("charge").remove(); play.hidden = false; })
      .catch((err) => { document.getElementById("charge").textContent = "Impossible de charger l'anatomie : " + err.message; console.error(err); });
  };
  m.enLecture = () => enLecture;
  return m;
}

// Trait d'ouverture de l'aorte (aortotomie) : demi-cercle pointillé posé sur la face avant de l'aorte ascendante,
// à « haut » cm au-dessus de la valve aortique. L'axe et le rayon de l'aorte sont mesurés sur le maillage.
export function incisionAorte(m, valve, haut = 2.2) {
  const p = m.pieces.aorte.geometry.attributes.position, v = V(0, 0, 0), proches = [];
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const d = v.distanceTo(valve); if (d > 1.5 && d < 5) proches.push(v.clone()); }
  const c1 = proches.reduce((a, b) => a.add(b), V(0, 0, 0)).multiplyScalar(1 / Math.max(1, proches.length));
  const axe = c1.clone().sub(valve).normalize(), o = valve.clone().addScaledVector(axe, haut);
  // rayon : distance moyenne à l'axe des points de la paroi à cette hauteur
  let r = 0, n = 0; for (const q of proches) { const w = q.clone().sub(o), h = w.dot(axe); if (Math.abs(h) < 0.5) { r += w.addScaledVector(axe, -h).length(); n++; } }
  r = n ? r / n : 1.4;
  const e1 = V(0, 0, 1).addScaledVector(axe, -axe.z).normalize(), e2 = axe.clone().cross(e1);
  const g = new THREE.Group(), mat = new THREE.MeshBasicMaterial({ color: "#14203a", transparent: true });
  const N = 15; for (let k = 0; k < N; k++) {
    const a0 = -1.9 + 3.8 * k / N, a1 = a0 + 3.8 / N * 0.7, pts = [];
    for (let j = 0; j <= 6; j++) { const a = mix(a0, a1, j / 6); pts.push(o.clone().addScaledVector(e1, Math.cos(a) * r * 1.06).addScaledVector(e2, Math.sin(a) * r * 1.06)); }
    const t = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 8, 0.17, 6, false), mat); t.renderOrder = 9; g.add(t);
  }
  g.userData.centre = o.clone().addScaledVector(e1, r * 1.06); g.visible = false; m.scene.add(g);
  return g;
}
