"""Assemble les pièces BodyParts3D (CC BY-SA 2.1 JP) d'une région en un seul fichier léger.
Usage : python -I construire.py <dossier_bp3d> <sortie_sans_extension>
Les poumons de BodyParts3D ne sont que des arbres bronchiques et vasculaires : on calcule leur surface
(enveloppe lisse autour de ces arbres, sans entrer dans le médiastin) par « surface nets »."""
import sys, os, json, struct
import numpy as np
from scipy import ndimage
base, sortie = sys.argv[1], sys.argv[2]
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(base, "partof_element_parts.txt"), encoding="utf-8")][1:]
by = {}
for cid, name, fj in rows: by.setdefault(name, []).append(fj)
D = os.path.join(base, "partof_BP3D_4.0_obj_99")
ZMIN, ZMAX, YC, ZC = 1000, 1480, -100, 1250
# nom, concepts, taille de cellule (mm) pour l'allègement, |x| max
GROUPES = [
 ("peau", ["skin"], 2.5, 230),
 ("os", ["rib cage", "sternum", "left clavicle", "right clavicle", "thoracic vertebral column", "cervical vertebral column",
         "scapular part of right pectoral girdle", "scapular part of left pectoral girdle"], 2.6, 230),
 ("trachee", ["trachea", "right main bronchus", "left main bronchus"], 1.0, 999),
 ("poumon_d", ["right lung"], 1.0, 999), ("poumon_g", ["left lung"], 1.0, 999),
 ("coeur", ["heart"], 2.0, 999),
 ("aorte", ["aorta", "brachiocephalic artery", "left common carotid artery", "left subclavian artery"], 1.6, 95),
 ("veines", ["superior vena cava", "right brachiocephalic vein", "left brachiocephalic vein"], 1.6, 999),
 ("oesophage", ["esophagus"], 1.5, 999),
]
def lire(fj):
    V, F = [], []
    for l in open(os.path.join(D, fj + ".obj"), encoding="utf-8", errors="ignore"):
        if l.startswith("v "): V.append([float(t) for t in l.split()[1:4]])
        elif l.startswith("f "):
            ids = [int(t.split("/")[0]) for t in l.split()[1:]]
            for k in range(1, len(ids) - 1): F.append([ids[0], ids[k], ids[k + 1]])
    return np.array(V, float), np.array(F, np.int64) - 1
def points(concepts):
    out = []
    for c in concepts:
        for f in by.get(c, []): out.append(lire(f)[0])
    return np.concatenate(out)

def enveloppe(concept, vox=2.5, rayon=16.0):
    """Surface lisse du poumon : voxels proches de l'arbre bronchique et vasculaire, moins le médiastin."""
    P = points([concept])
    lo = P.min(0) - 30; dims = np.ceil((P.max(0) + 30 - lo) / vox).astype(int) + 1
    def vox_de(Q):
        m = np.zeros(dims, bool); ij = np.floor((Q - lo) / vox).astype(int)
        ok = ((ij >= 0) & (ij < dims)).all(1); ij = ij[ok]; m[ij[:, 0], ij[:, 1], ij[:, 2]] = True; return m
    arbre = vox_de(P)
    dedans = ndimage.distance_transform_edt(~arbre) * vox < rayon
    dedans = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(dedans, 8), iterations=6)[8:-8, 8:-8, 8:-8])
    # le médiastin (cœur, gros vaisseaux, trachée, œsophage) reste libre, avec 4 mm de marge
    med = vox_de(points(["heart", "aorta", "superior vena cava", "right brachiocephalic vein", "left brachiocephalic vein",
                         "trachea", "esophagus", "pulmonary trunk"]))
    med = ndimage.binary_fill_holes(ndimage.binary_dilation(med, iterations=2))
    med = ndimage.distance_transform_edt(~med) * vox < 4
    dedans &= ~med
    dedans = ndimage.binary_opening(dedans, iterations=1)
    lab, n = ndimage.label(dedans); taille = ndimage.sum(dedans, lab, range(1, n + 1)); dedans = lab == (1 + int(np.argmax(taille)))
    f = ndimage.gaussian_filter(dedans.astype(float), 2.4)
    # surface nets
    c = [f[i:f.shape[0] - 1 + i, j:f.shape[1] - 1 + j, k:f.shape[2] - 1 + k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    C = np.stack(c, -1); haut = C > 0.5
    actif = haut.any(-1) & ~haut.all(-1)
    ids = -np.ones(actif.shape, np.int64); ids[actif] = np.arange(actif.sum())
    coins = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)], float)
    aretes = [(a, b) for a in range(8) for b in range(a + 1, 8) if np.abs(coins[a] - coins[b]).sum() == 1]
    Ca = C[actif]; som = np.zeros((len(Ca), 3)); cnt = np.zeros(len(Ca))
    for a, b in aretes:
        x = (Ca[:, a] > 0.5) != (Ca[:, b] > 0.5)
        t = np.clip((0.5 - Ca[:, a]) / (Ca[:, b] - Ca[:, a] + 1e-9), 0, 1)
        som[x] += coins[a] + t[x, None] * (coins[b] - coins[a]); cnt[x] += 1
    V = (np.argwhere(actif) + som / cnt[:, None]) * vox + lo + vox / 2
    F = []
    H = f > 0.5
    for ax in range(3):
        a1, a2 = [d for d in range(3) if d != ax]
        sl0 = [slice(None)] * 3; sl1 = [slice(None)] * 3; sl0[ax] = slice(0, -1); sl1[ax] = slice(1, None)
        e = H[tuple(sl0)] != H[tuple(sl1)]; sens = H[tuple(sl0)]
        for p in np.argwhere(e):
            if p[a1] == 0 or p[a2] == 0: continue
            q = [p.copy() for _ in range(4)]
            q[0][a1] -= 1; q[0][a2] -= 1; q[1][a2] -= 1; q[3][a1] -= 1
            try: v = [ids[tuple(r)] for r in q]
            except IndexError: continue
            if min(v) < 0: continue
            if sens[tuple(p)] ^ (ax == 1): v = v[::-1]
            F += [[v[0], v[1], v[2]], [v[0], v[2], v[3]]]
    F = np.array(F, np.int64)
    # lissage (Laplacien) pour un aspect de vrai poumon
    voisins = [[] for _ in range(len(V))]
    for a, b, c2 in F:
        voisins[a] += [b, c2]; voisins[b] += [a, c2]; voisins[c2] += [a, b]
    nb = [np.unique(v) for v in voisins]
    for _ in range(10):
        V = 0.5 * V + 0.5 * np.array([V[n].mean(0) if len(n) else V[i] for i, n in enumerate(nb)])
    # orientation : normales vers l'extérieur (loin du centre du poumon, en moyenne)
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    g = np.stack(np.gradient(f), -1)
    ij = np.clip(np.round((V[F].mean(1) - lo) / vox).astype(int), 0, np.array(f.shape) - 1)
    mauvais = (nrm * g[ij[:, 0], ij[:, 1], ij[:, 2]]).sum(1) > 0      # le gradient monte vers l'intérieur
    F[mauvais] = F[mauvais][:, ::-1]
    print(concept, "enveloppe :", len(V), "sommets", len(F), "triangles")
    return V, F

deja, entetes, blocs, off = set(), [], [], 0
for nom, cs, cell, xmax in GROUPES:
    fjs = [f for f in sorted({f for c in cs for f in by.get(c, [])}) if f not in deja]; deja.update(fjs)
    if nom.startswith("poumon"):
        V, F = enveloppe(cs[0])
    else:
        Vs, Fs, n = [], [], 0
        for f in fjs:
            V, F = lire(f); Vs.append(V); Fs.append(F + n); n += len(V)
        V, F = np.concatenate(Vs), np.concatenate(Fs)
    # recadrage sur le thorax et le cou
    ok = (V[:, 2] > ZMIN) & (V[:, 2] < ZMAX) & (np.abs(V[:, 0]) < xmax)
    F = F[ok[F].all(1)]
    # allègement par regroupement des sommets proches (cellule de « cell » mm)
    cle = np.floor(V / cell).astype(np.int64)
    _, inv = np.unique(cle, axis=0, return_inverse=True); inv = inv.ravel()
    Fc = inv[F]; Fc = Fc[(Fc[:, 0] != Fc[:, 1]) & (Fc[:, 1] != Fc[:, 2]) & (Fc[:, 0] != Fc[:, 2])]
    _, garde = np.unique(np.sort(Fc, 1), axis=0, return_index=True); Fc = Fc[np.sort(garde)]
    utiles = np.unique(Fc); remap = -np.ones(inv.max() + 1, np.int64); remap[utiles] = np.arange(len(utiles))
    somme = np.zeros((inv.max() + 1, 3)); cnt = np.zeros(inv.max() + 1)
    np.add.at(somme, inv, V); np.add.at(cnt, inv, 1)
    P = (somme[utiles] / cnt[utiles, None])
    Fc = remap[Fc]
    # repère three.js en cm : x = gauche du patient, y = haut, z = avant
    P3 = np.stack([P[:, 0], P[:, 2] - ZC, -(P[:, 1] - YC)], 1) / 10.0
    q = np.round(P3 * 100).astype(np.int16)            # 0,1 mm
    idx = Fc.astype(np.uint32 if len(P) > 65535 else np.uint16)
    b1, b2 = q.tobytes(), idx.tobytes()
    pad = lambda b: b + b"\0" * ((-len(b)) % 4)
    b1, b2 = pad(b1), pad(b2)
    entetes.append({"nom": nom, "sommets": len(P), "triangles": len(Fc), "pos": off, "idx": off + len(b1),
                    "idx32": len(P) > 65535, "concepts": cs})
    blocs += [b1, b2]; off += len(b1) + len(b2)
    print(nom, len(fjs), "fichiers ->", len(P), "sommets", len(Fc), "triangles")
open(sortie + ".bin", "wb").write(b"".join(blocs))
json.dump({"source": "BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 JP — allégé et recadré",
           "unite": "cm, positions entières en 0,1 mm (Int16 / 100)", "groupes": entetes}, open(sortie + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("total", off // 1024, "Ko")
