"""Modèle 3D pour la coronarographie : cœur, artères coronaires, aorte, artères du bras droit, peau et os du thorax
(BodyParts3D, CC BY-SA 2.1 JP), plus le chemin du cathéter (poignet droit -> aorte -> entrée de la coronaire gauche),
la distance de chaque point de la coronaire gauche à son entrée (pour l'animation du produit de contraste)
et un rétrécissement sur l'artère interventriculaire antérieure.
Usage : python -I construire_coronaro.py <dossier_bp3d> <sortie_sans_extension>"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, connected_components

base, sortie = sys.argv[1], sys.argv[2]
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(base, "partof_element_parts.txt"), encoding="utf-8")][1:]
by = {}
for cid, name, fj in rows: by.setdefault(name, []).append(fj)
D = os.path.join(base, "partof_BP3D_4.0_obj_99")
YC, ZC = -100, 1250
present = lambda fs: [f for f in fs if os.path.exists(os.path.join(D, f + ".obj"))]
fichiers = lambda cs: sorted({f for c in cs for f in present(by.get(c, []))})

def lire(fj):
    V, F = [], []
    for l in open(os.path.join(D, fj + ".obj"), encoding="utf-8", errors="ignore"):
        if l.startswith("v "): V.append([float(t) for t in l.split()[1:4]])
        elif l.startswith("f "):
            ids = [int(t.split("/")[0]) for t in l.split()[1:]]
            for k in range(1, len(ids) - 1): F.append([ids[0], ids[k], ids[k + 1]])
    return np.array(V, float), np.array(F, np.int64) - 1
def assembler(fjs):
    Vs, Fs, n = [], [], 0
    for f in fjs:
        V, F = lire(f); Vs.append(V); Fs.append(F + n); n += len(V)
    return np.concatenate(Vs), np.concatenate(Fs)
def alleger(V, F, cell):
    cle = np.floor(V / cell).astype(np.int64)
    _, inv = np.unique(cle, axis=0, return_inverse=True); inv = inv.ravel()
    Fc = inv[F]; Fc = Fc[(Fc[:, 0] != Fc[:, 1]) & (Fc[:, 1] != Fc[:, 2]) & (Fc[:, 0] != Fc[:, 2])]
    _, garde = np.unique(np.sort(Fc, 1), axis=0, return_index=True); Fc = Fc[np.sort(garde)]
    utiles = np.unique(Fc); remap = -np.ones(inv.max() + 1, np.int64); remap[utiles] = np.arange(len(utiles))
    somme = np.zeros((inv.max() + 1, 3)); cnt = np.zeros(inv.max() + 1)
    np.add.at(somme, inv, V); np.add.at(cnt, inv, 1)
    return somme[utiles] / cnt[utiles, None], remap[Fc]
def graphe(V, F=None, k=8, rmax=3.0):
    """voisins : arêtes du maillage + k plus proches voisins (pour relier les pièces séparées)"""
    d, j = cKDTree(V).query(V, k + 1)
    i = np.repeat(np.arange(len(V)), k); d = d[:, 1:].ravel(); j = j[:, 1:].ravel()
    ok = d < rmax; I, J, W = [i[ok]], [j[ok]], [d[ok]]
    if F is not None:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            I.append(F[:, a]); J.append(F[:, b]); W.append(np.linalg.norm(V[F[:, a]] - V[F[:, b]], axis=1))
    I, J, W = map(np.concatenate, (I, J, W))
    G = coo_matrix((W + 1e-6, (I, J)), shape=(len(V), len(V))).tocsr(); G = G.maximum(G.T)
    # ponts entre pièces séparées (jusqu'à 8 mm), seulement entre composantes différentes
    n, lab = connected_components(G, directed=False)
    if n > 1:
        d, j = cKDTree(V).query(V, 48, distance_upper_bound=14.0)
        i = np.repeat(np.arange(len(V)), 48); d = d.ravel(); j = j.ravel()
        ok = np.isfinite(d); i, j, d = i[ok], j[ok], d[ok]
        ok = lab[i] != lab[j]; i, j, d = i[ok], j[ok], d[ok]
        P = coo_matrix((d * 3 + 1e-6, (i, j)), shape=G.shape).tocsr()
        G = G.maximum(P.maximum(P.T)) if P.nnz else G
    return G
def lisser(P, w):
    if len(P) < w: return P
    k = np.ones(w) / w; Q = P.copy()
    for a in range(3): Q[w // 2: len(P) - w // 2, a] = np.convolve(P[:, a], k, "valid")
    return Q
def reechantillonner(P, pas):
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    s = np.arange(0, L[-1], pas)
    return np.stack([np.interp(s, L, P[:, a]) for a in range(3)], 1)
def centres(P, V, G, tree, rayon=22.0, epais=1.6):
    """ramène un chemin tracé sur la paroi au centre du vaisseau : centre de la section (anneau) autour de chaque point"""
    T = np.gradient(lisser(P, 9), axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    out = []
    for p, t in zip(P, T):
        c = np.array(tree.query_ball_point(p, rayon))
        c = c[np.abs((V[c] - p) @ t) < epais]
        if len(c) < 4: out.append(p); continue
        n, lab = connected_components(G[c][:, c], directed=False)
        proche = np.argmin(np.linalg.norm(V[c] - p, axis=1))
        out.append(V[c[lab == lab[proche]]].mean(0))
    return np.array(out)

# ---------- groupes ----------
corG = fichiers(["left coronary artery"]); corD = fichiers(["right coronary artery"])
sinus = fichiers(["coronary sinus tree", "coronary sinus"])
pulm = fichiers(["pulmonary trunk"])
coeur = [f for f in fichiers(["heart"]) if f not in set(corG + corD + sinus + pulm)]
aorte = fichiers(["ascending aorta", "arch of aorta", "descending thoracic aorta"])
bras = [f for f in fichiers(["brachiocephalic artery", "right subclavian artery"]) if f not in set(aorte)]
radiale = fichiers(["right radial artery"]); ivA = fichiers(["anterior interventricular branch of left coronary artery"])
os_ = fichiers(["rib cage", "sternum", "left clavicle", "right clavicle", "thoracic vertebral column", "cervical vertebral column",
                "scapular part of right pectoral girdle", "scapular part of left pectoral girdle"])
print("fichiers :", {k: len(v) for k, v in dict(corG=corG, corD=corD, coeur=coeur, aorte=aorte, bras=bras, radiale=radiale, ivA=ivA, os=os_).items()})

def tube(pts, r, n=14):
    """tube lisse le long de quelques points (artère humérale, absente des fichiers disponibles : tracée en schéma)"""
    from scipy.interpolate import CubicSpline
    pts = np.array(pts, float); t = np.linspace(0, 1, len(pts)); cs = CubicSpline(t, pts)
    s = np.linspace(0, 1, 80); C = cs(s); T = cs(s, 1); T /= np.linalg.norm(T, axis=1)[:, None]
    a = np.cross(T, [0.3, 0.2, 0.93]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(T, a)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = (C[:, None, :] + r * (np.cos(th)[None, :, None] * a[:, None, :] + np.sin(th)[None, :, None] * b[:, None, :])).reshape(-1, 3)
    F = []
    for i in range(len(s) - 1):
        for k in range(n):
            q0, q1, q2, q3 = i * n + k, i * n + (k + 1) % n, (i + 1) * n + k, (i + 1) * n + (k + 1) % n
            F += [[q0, q2, q1], [q1, q2, q3]]
    return V, np.array(F)
_Vb, _Fb = assembler(bras)
_n, _lab = connected_components(graphe(_Vb, _Fb), directed=False)
_r = cKDTree(_Vb).query(assembler(radiale)[0][0])[1]
bas = _Vb[_lab == _lab[_r]]; A = bas[np.argmax(bas[:, 2])]   # haut des artères de l'avant-bras (pli du coude)
haut = _Vb[(_Vb[:, 2] > 1240) & (_Vb[:, 0] < -170)]; B = haut[np.argmin(haut[:, 2])]
Vh, Fh = tube([A, (A + B) / 2 + [6, -4, 0], B], 2.4)
HUMERALE = (A, B)
print("artère humérale (schéma) :", A.round(), "->", B.round())
def bras_complet(): return np.concatenate([_Vb, Vh]), np.concatenate([_Fb, Fh + len(_Vb)])
# ---------- chemin du cathéter (sur les maillages complets, en mm) ----------
Vb, Fb = bras_complet(); Va, Fa = assembler(aorte); Vg, Fg = assembler(corG)
Vr, _ = assembler(radiale)
Vt = np.concatenate([Vb, Va, Vg]); Ft = np.concatenate([Fb, Fa + len(Vb), Fg + len(Vb) + len(Va)])
src = np.concatenate([np.zeros(len(Vb), int), np.ones(len(Va), int), 2 * np.ones(len(Vg), int)])
G = graphe(Vt, Ft); tree = cKDTree(Vt)
Vr2 = Vr[(Vr[:, 2] > 815) & (Vr[:, 2] < 845)]; depart = int(cKDTree(Vt).query(Vr2[np.argmin(np.abs(Vr2[:, 2] - 830))])[1])
# entrée de la coronaire gauche : point de la coronaire gauche le plus proche de l'aorte
dA, jA = cKDTree(Va).query(Vg); ostium = len(Vb) + len(Va) + int(np.argmin(dA))
dist, pred = dijkstra(G, indices=depart, return_predecessors=True)
assert np.isfinite(dist[ostium]), "chemin interrompu"
chem = [ostium]
while chem[-1] != depart: chem.append(pred[chem[-1]])
chem = chem[::-1]
dans_aorte = [i for i, v in enumerate(chem) if src[v] == 1]
coupe = dans_aorte[-1] if dans_aorte else len(chem) - 1
P = reechantillonner(Vt[chem[:coupe + 1]], 1.5)
P = centres(P, Vt, G, tree)
P = reechantillonner(lisser(lisser(P, 7), 7), 2.0)
# bout : début de la coronaire gauche (centre des points à moins de 5 mm de l'entrée)
Og = Vt[ostium]; dbt = np.linalg.norm(Vg - Og, axis=1)
debutLCA = Vg[(dbt > 3) & (dbt < 7)].mean(0)
print("chemin :", len(P), "points,", round(float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())), "mm ; départ", Vt[depart].round(), "entrée", Og.round())

# ---------- export ----------
def vers3(P): return np.stack([P[:, 0], P[:, 2] - ZC, -(P[:, 1] - YC)], 1) / 10.0
GROUPES = [("peau", fichiers(["skin"]), 4.0), ("os", os_, 2.6), ("coeur", coeur, 1.3), ("pulmonaire", pulm, 1.2), ("aorte", aorte, 1.2),
           ("bras", "bras", 0.8), ("cor_d", corD, 0.45), ("cor_g", corG, 0.45)]
entetes, blocs, off = [], [], 0
pad = lambda b: b + b"\0" * ((-len(b)) % 4)
info = {}
for nom, fjs, cell in GROUPES:
    V, F = bras_complet() if fjs == "bras" else assembler(fjs)
    if nom == "peau":
        ok = V[:, 2] > 700; F = F[ok[F].all(1)]
    P2, F2 = alleger(V, F, cell)
    attr = None
    if nom == "cor_d":   # distance de chaque point à l'entrée de la coronaire droite (pour placer son nom)
        Gd = graphe(P2, F2, k=6, rmax=1.5)
        o = int(np.argmin(cKDTree(Va).query(P2)[0]))
        dd = dijkstra(Gd, indices=o); dd[~np.isfinite(dd)] = dd[np.isfinite(dd)].max()
        attr = np.clip(np.round(dd * 10), 0, 65535).astype(np.uint16)
    if nom == "cor_g":
        Gc = graphe(P2, F2, k=6, rmax=1.5)
        o = int(np.argmin(np.linalg.norm(P2 - Og, axis=1)))
        dc = dijkstra(Gc, indices=o); dc[~np.isfinite(dc)] = dc[np.isfinite(dc)].max()
        # rétrécissement : sur l'interventriculaire antérieure, à ~30 mm de l'entrée
        Vi, _ = assembler(ivA); surIVA = cKDTree(Vi).query(P2)[0] < 0.8
        cand = np.where(surIVA & (dc > 26) & (dc < 34))[0]
        st = P2[cand].mean(0)
        # axe local de l'artère autour du rétrécissement
        prox = np.where(surIVA & (np.linalg.norm(P2 - st, axis=1) < 9))[0]
        u, s_, vt = np.linalg.svd(P2[prox] - P2[prox].mean(0)); axe = vt[0]
        # centre local : moyenne des points de la section
        sec = prox[np.abs((P2[prox] - st) @ axe) < 1.0]; ctr = P2[sec].mean(0)
        for i in np.where(np.linalg.norm(P2 - ctr, axis=1) < 11)[0]:
            if not surIVA[i]: continue
            a = (P2[i] - ctr) @ axe; radial = P2[i] - ctr - a * axe
            P2[i] = ctr + a * axe + radial * (1 - 0.8 * np.exp(-(a / 4.0) ** 2))
        info["stenose"] = vers3(ctr[None])[0].round(3).tolist(); info["stenoseAxe"] = [round(float(axe[0]), 3), round(float(axe[2]), 3), round(float(-axe[1]), 3)]
        # chemin dans la coronaire gauche, de son entrée jusqu'au rétrécissement (pour le ballonnet de l'angioplastie)
        dc2, pred = dijkstra(Gc, indices=o, return_predecessors=True)
        j = int(np.argmin(np.linalg.norm(P2 - ctr, axis=1)) ); suite = []
        while j >= 0 and j != o: suite.append(j); j = int(pred[j])
        suite = suite[::-1]; arbre = cKDTree(P2)
        cc = np.array([P2[arbre.query_ball_point(P2[i], 2.2)].mean(0) for i in suite] + [ctr])
        for _ in range(6): cc[1:-1] = (cc[:-2] + cc[1:-1] + cc[2:]) / 3
        info["cheminCor"] = vers3(cc[::2]).round(3).tolist()
        attr = np.clip(np.round(dc * 10), 0, 65535).astype(np.uint16)
        info["corG_max"] = round(float(dc.max()) / 10, 2)
    P3 = vers3(P2)
    q = np.round(P3 * 100).astype(np.int16)
    idx = F2.astype(np.uint32 if len(P2) > 65535 else np.uint16)
    b1, b2 = pad(q.tobytes()), pad(idx.tobytes())
    e = {"nom": nom, "sommets": len(P2), "triangles": len(F2), "pos": off, "idx": off + len(b1), "idx32": len(P2) > 65535}
    blocs += [b1, b2]; off += len(b1) + len(b2)
    if attr is not None:
        b3 = pad(attr.tobytes()); e["dist"] = off; blocs.append(b3); off += len(b3)
    entetes.append(e)
    print(nom, len(fjs), "fichiers ->", len(P2), "sommets", len(F2), "triangles")
open(sortie + ".bin", "wb").write(b"".join(blocs))
json.dump({"source": "BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 JP — allégé et recadré",
           "unite": "cm, positions entières en 0,1 mm (Int16 / 100) ; dist : distance à l'entrée de la coronaire gauche en 0,1 mm (Uint16)",
           "groupes": entetes, "chemin": vers3(P).round(3).tolist(), "bout": vers3(debutLCA[None])[0].round(3).tolist(),
           "entree": vers3(Og[None])[0].round(3).tolist(), **info},
          open(sortie + ".json", "w", encoding="utf-8"), ensure_ascii=False)
print("total", off // 1024, "Ko", info)
