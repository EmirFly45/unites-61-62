"""Surfaces des lobes pulmonaires, reconstruites à partir de BodyParts3D (CC BY-SA 2.1 JP).
BodyParts3D ne donne pas la surface du poumon : seulement l'arbre bronchique de chaque lobe. Chaque lobe est donc
reconstruit comme le volume de la cavité thoracique le plus proche de ses propres bronches : à l'intérieur des côtes,
au-dessus du diaphragme, hors du cœur et du médiastin. Les lobes se touchent aux scissures.
Usage : python -I poumons_volume.py <dossier_bp3d> <dossier_sortie_obj>
Sortie : un fichier OBJ par lobe (mm, repère BodyParts3D), lu ensuite par construire_scene3d.py (clé « obj »)."""
import sys, os
import numpy as np
from scipy.spatial import cKDTree, Delaunay
from scipy import ndimage

base, sortie = sys.argv[1], sys.argv[2]
os.makedirs(sortie, exist_ok=True)
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(base, "partof_element_parts.txt"), encoding="utf-8")][1:]
by = {}
for cid, name, fj in rows: by.setdefault(name, []).append(fj)
D = os.path.join(base, "partof_BP3D_4.0_obj_99")
def points(concepts):
    P = []
    for c in concepts:
        for fj in by.get(c, []):
            p = os.path.join(D, fj + ".obj")
            if os.path.exists(p):
                P += [[float(t) for t in l.split()[1:4]] for l in open(p, encoding="utf-8", errors="ignore") if l.startswith("v ")]
    return np.array(P)

LOBES = {"lsd": ["upper lobe of right lung"], "lmd": ["middle lobe of lung"], "lid": ["lower lobe of right lung"],
         "lsg": ["upper lobe of left lung"], "lig": ["lower lobe of left lung"]}
arbres = {k: points(c) for k, c in LOBES.items()}
for k, a in arbres.items():   # retirer les sommets isolés loin du reste de l'arbre (pièces erronées)
    med = np.median(a, 0); d = np.linalg.norm(a - med, axis=1); arbres[k] = a[d < np.percentile(d, 99.5) * 1.05]
cotes, diaph, coeur = points(["rib cage"]), points(["diaphragm"]), points(["heart"])
med = points(["trachea", "right main bronchus", "left main bronchus", "esophagus", "descending thoracic aorta", "arch of aorta", "ascending aorta", "superior vena cava", "pulmonary trunk"])
tous = np.concatenate(list(arbres.values()))
H = 4.0                                     # taille des voxels (mm)
lo = tous.min(0) - 40; hi = tous.max(0) + 40
lo[2] = max(lo[2], diaph[:, 2].min()); hi[2] = min(hi[2], tous[:, 2].max() + 25)
nx, ny, nz = np.ceil((hi - lo) / H).astype(int)
gx, gy, gz = [lo[a] + H * (np.arange(n) + 0.5) for a, n in enumerate((nx, ny, nz))]
G = np.stack(np.meshgrid(gx, gy, gz, indexing="ij"), -1).reshape(-1, 3)
print("grille", nx, ny, nz)
# 1. dans la cage thoracique : enveloppe convexe des côtes, tranche par tranche (bandes de 30 mm)
dedans = np.zeros(len(G), bool)
for z0 in np.arange(lo[2], hi[2], 15.0):
    s = cotes[(cotes[:, 2] > z0 - 15) & (cotes[:, 2] < z0 + 30)]
    if len(s) < 20: continue
    sel = (G[:, 2] >= z0) & (G[:, 2] < z0 + 15)
    try: dedans[sel] = Delaunay(s[:, :2]).find_simplex(G[sel][:, :2]) >= 0
    except Exception: pass
dedans = ndimage.binary_erosion(dedans.reshape(nx, ny, nz), iterations=3).ravel()   # sous la face interne des côtes
# sommet du thorax : l'apex des poumons ne dépasse guère l'arbre bronchique
dedans &= G[:, 2] < tous[:, 2].max() + 22
# 2. au-dessus du diaphragme (pour chaque colonne x,y : le haut du diaphragme)
t = cKDTree(diaph[:, :2]); d, j = t.query(G[:, :2], k=12)
zd = np.where(np.isfinite(d), diaph[np.minimum(j, len(diaph) - 1), 2], -1e9).max(1)
loin = d[:, 0] > 25
dedans &= (G[:, 2] > zd + 4) | loin
# 3. hors du cœur (enveloppe convexe un peu agrandie) et hors du médiastin
ce = coeur.mean(0); cg = ce + (coeur - ce) * 1.08
dedans &= Delaunay(cg).find_simplex(G) < 0
dedans &= cKDTree(med).query(G, distance_upper_bound=10.0)[0] > 10.0
# devant le cœur : les poumons laissent une partie de la face avant du cœur à découvert (médiastin antérieur, incisure cardiaque)
cx = coeur[:, [0, 2]]; ctr = cx.mean(0); proj = Delaunay(ctr + (cx - ctr) * 0.72)
dedans &= ~((proj.find_simplex(G[:, [0, 2]]) >= 0) & (G[:, 1] < ce[1] + 10))
# 4. lobe = arbre bronchique le plus proche (et pas trop loin)
lab = np.concatenate([np.full(len(a), i) for i, a in enumerate(arbres.values())])
d, j = cKDTree(tous).query(G, distance_upper_bound=60.0)
ok = dedans & np.isfinite(d)
L = np.full(len(G), -1); L[ok] = lab[j[ok]]
L = L.reshape(nx, ny, nz)
noms = list(arbres)
for i, nom in enumerate(noms):
    M = L == i
    M = ndimage.binary_opening(M, iterations=1)
    lbl, n = ndimage.label(M)
    if n > 1:   # garder la plus grande pièce
        tailles = ndimage.sum(M, lbl, range(1, n + 1)); M = lbl == (1 + int(np.argmax(tailles)))
    M = ndimage.binary_fill_holes(M)
    # surface : faces entre voxel plein et voxel vide, puis lissage (Taubin)
    Mp = np.pad(M, 1)
    sommets, idx, faces = {}, [], []
    def s(i3):
        k = tuple(i3)
        if k not in sommets: sommets[k] = len(sommets)
        return sommets[k]
    pleins = np.argwhere(Mp)
    for ax in range(3):
        for sens in (-1, 1):
            v = np.zeros(3, int); v[ax] = sens
            voisin = Mp[tuple((pleins + v).T)]
            for c in pleins[~voisin]:
                b = c.copy();
                if sens > 0: b[ax] += 1
                u, w = [a for a in range(3) if a != ax]
                q = [b.copy() for _ in range(4)]
                q[1][u] += 1; q[2][u] += 1; q[2][w] += 1; q[3][w] += 1
                ids = [s(x) for x in q]
                if (sens > 0) == ((ax == 1)): ids = ids[::-1]
                faces += [[ids[0], ids[1], ids[2]], [ids[0], ids[2], ids[3]]]
    V = np.array(sorted(sommets, key=sommets.get), float); F = np.array(faces)
    V = lo + (V - 1) * H
    # lissage de Taubin (garde le volume)
    nb = [[] for _ in range(len(V))]
    for a, b, c in F: nb[a] += [b, c]; nb[b] += [a, c]; nb[c] += [a, b]
    nb = [np.unique(x) for x in nb]
    deg = np.array([len(x) for x in nb]); ii = np.repeat(np.arange(len(V)), deg); jj = np.concatenate(nb)
    for it in range(60):
        for f in (0.6, -0.63):
            moy = np.zeros_like(V); np.add.at(moy, ii, V[jj]); moy /= deg[:, None]
            V = V + f * (moy - V)
    with open(os.path.join(sortie, nom + ".obj"), "w") as o:
        o.write("".join(f"v {x:.2f} {y:.2f} {z:.2f}\n" for x, y, z in V))
        o.write("".join(f"f {a+1} {b+1} {c+1}\n" for a, b, c in F))
    print(nom, int(M.sum()), "voxels", len(V), "sommets", len(F), "triangles")
