"""Modèle 3D d'une région du corps à partir de BodyParts3D (CC BY-SA 2.1 JP), décrit par un fichier de configuration.
Sortie : <sortie>.bin (positions Int16 en 0,1 mm, indices, attributs) et <sortie>.json (groupes, chemins, repères).
Usage : python -I construire_scene3d.py <dossier_bp3d> <config.json> <sortie_sans_extension>

Configuration (JSON) :
  centre : [yc, zc] en mm ; la scène est en cm : X = x/10, Y = (z - zc)/10, Z = -(y - yc)/10
  groupes : [{nom, concepts:[...], exclure:[concepts ou noms de groupes], cell (mm), boite:{x:[a,b], y:[..], z:[..]},
              dist:{de:[x,y,z] | "groupe:<nom>"}        -> attribut « dist » : distance le long du vaisseau (cm)
              terr:[[concepts...], [concepts...], ...]  -> attribut « terr » : numéro du groupe de concepts le plus proche
              obj:[chemins .obj]                         -> surfaces fournies à la place des concepts (ex. lobes de poumons_volume.py) }]
  chemins : [{nom, groupes:[noms], de:[x,y,z], a:[x,y,z], pas (mm)}]  -> ligne centrale (cm), par le plus court chemin dans les vaisseaux
  reperes : {nom: [concepts]}  -> centre et boîte (cm) de ces concepts
"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, connected_components

base, conf, sortie = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8")), sys.argv[3]
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(base, "partof_element_parts.txt"), encoding="utf-8")][1:]
by = {}
for cid, name, fj in rows: by.setdefault(name, []).append(fj)
D = os.path.join(base, "partof_BP3D_4.0_obj_99")
YC, ZC = conf["centre"]
present = lambda fs: [f for f in fs if os.path.exists(os.path.join(D, f + ".obj"))]
def fichiers(cs):
    manque = [c for c in cs if not present(by.get(c, []))]
    if manque: print("  concepts sans fichier :", manque)
    return sorted({f for c in cs for f in present(by.get(c, []))})
_cache = {}
def lire(fj):
    if fj in _cache: return _cache[fj]
    V, F = [], []
    for l in open(os.path.join(D, fj + ".obj"), encoding="utf-8", errors="ignore"):
        if l.startswith("v "): V.append([float(t) for t in l.split()[1:4]])
        elif l.startswith("f "):
            ids = [int(t.split("/")[0]) for t in l.split()[1:]]
            for k in range(1, len(ids) - 1): F.append([ids[0], ids[k], ids[k + 1]])
    _cache[fj] = (np.array(V, float), np.array(F, np.int64) - 1); return _cache[fj]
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
    d, j = cKDTree(V).query(V, k + 1)
    i = np.repeat(np.arange(len(V)), k); d = d[:, 1:].ravel(); j = j[:, 1:].ravel()
    ok = d < rmax; I, J, W = [i[ok]], [j[ok]], [d[ok]]
    if F is not None:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            I.append(F[:, a]); J.append(F[:, b]); W.append(np.linalg.norm(V[F[:, a]] - V[F[:, b]], axis=1))
    I, J, W = map(np.concatenate, (I, J, W))
    G = coo_matrix((W + 1e-6, (I, J)), shape=(len(V), len(V))).tocsr(); G = G.maximum(G.T)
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
    s = np.arange(0, L[-1], pas); s = np.append(s, L[-1])
    return np.stack([np.interp(s, L, P[:, a]) for a in range(3)], 1)
def centres(P, V, G, tree, rayon=22.0, epais=1.6):
    T = np.gradient(lisser(P, 9), axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    out = []
    for p, t in zip(P, T):
        c = np.array(tree.query_ball_point(p, rayon))
        if len(c) == 0: out.append(p); continue
        c = c[np.abs((V[c] - p) @ t) < epais]
        if len(c) < 4: out.append(p); continue
        n, lab = connected_components(G[c][:, c], directed=False)
        proche = np.argmin(np.linalg.norm(V[c] - p, axis=1))
        out.append(V[c[lab == lab[proche]]].mean(0))
    return np.array(out)
def vers3(P): P = np.atleast_2d(P); return np.stack([P[:, 0], P[:, 2] - ZC, -(P[:, 1] - YC)], 1) / 10.0
def dans(V, boite):
    ok = np.ones(len(V), bool)
    for a, k in enumerate("xyz"):
        if k in boite: ok &= (V[:, a] >= boite[k][0]) & (V[:, a] <= boite[k][1])
    return ok

# ---------- groupes ----------
noms = {}
for g in conf["groupes"]:
    if "obj" in g:   # surfaces fournies (OBJ en mm, repère BodyParts3D), chemins relatifs au fichier de configuration
        noms[g["nom"]] = [os.path.splitext(os.path.abspath(os.path.join(os.path.dirname(sys.argv[2]), o)))[0] for o in g["obj"]]; continue
    fs = fichiers(g["concepts"]); ex = set()
    for e in g.get("exclure", []): ex |= set(noms.get(e, fichiers([e])))
    noms[g["nom"]] = [f for f in fs if f not in ex]
entetes, blocs, off, info = [], [], 0, {"reperes": {}, "chemins": {}, "groupesInfo": {}}
pad = lambda b: b + b"\0" * ((-len(b)) % 4)
for g in conf["groupes"]:
    nom = g["nom"]; fjs = noms[nom]
    if not fjs: print("!! groupe vide :", nom); continue
    V, F = assembler(fjs)
    if "boite" in g:
        ok = dans(V, g["boite"]); F = F[ok[F].all(1)]
    P2, F2 = alleger(V, F, g.get("cell", 1.0))
    attrs = {}
    if "dist" in g:
        Gc = graphe(P2, F2, k=6, rmax=g.get("cell", 1.0) * 3)
        de = g["dist"]["de"]
        o = int(np.argmin(np.linalg.norm(P2 - np.array(de, float), axis=1)))
        dc = dijkstra(Gc, indices=o); dc[~np.isfinite(dc)] = dc[np.isfinite(dc)].max()
        attrs["dist"] = np.clip(np.round(dc * 10), 0, 65535).astype(np.uint16)   # 0,1 mm -> /100 = cm
        info["groupesInfo"].setdefault(nom, {})["distMax"] = round(float(dc.max()) / 10, 2)
    if "terr" in g:
        arbres = [cKDTree(assembler(fichiers(cs))[0]) for cs in g["terr"]]
        dd = np.stack([a.query(P2)[0] for a in arbres], 1)
        attrs["terr"] = np.argmin(dd, 1).astype(np.uint16)
    q = np.round(vers3(P2) * 100).astype(np.int16)
    idx = F2.astype(np.uint32 if len(P2) > 65535 else np.uint16)
    b1, b2 = pad(q.tobytes()), pad(idx.tobytes())
    e = {"nom": nom, "sommets": len(P2), "triangles": len(F2), "pos": off, "idx": off + len(b1), "idx32": len(P2) > 65535}
    blocs += [b1, b2]; off += len(b1) + len(b2)
    for k, a in attrs.items():
        b3 = pad(a.tobytes()); e[k] = off; blocs.append(b3); off += len(b3)
    entetes.append(e)
    c3 = vers3(P2)
    info["groupesInfo"].setdefault(nom, {}).update(centre=c3.mean(0).round(2).tolist(), min=c3.min(0).round(2).tolist(), max=c3.max(0).round(2).tolist())
    print(f"{nom:14s} {len(fjs):4d} fichiers -> {len(P2):6d} sommets {len(F2):6d} triangles")

# ---------- chemins (lignes centrales) ----------
for c in conf.get("chemins", []):
    fs = sorted({f for n in c["groupes"] for f in noms[n]})
    V, F = assembler(fs); G = graphe(V, F); tree = cKDTree(V)
    a = int(tree.query(c["de"])[1]); b = int(tree.query(c["a"])[1])
    dist, pred = dijkstra(G, indices=a, return_predecessors=True)
    assert np.isfinite(dist[b]), "chemin interrompu : " + c["nom"]
    ch = [b]
    while ch[-1] != a: ch.append(pred[ch[-1]])
    P = reechantillonner(V[ch[::-1]], 1.5)
    if c.get("centrer", True): P = centres(P, V, G, tree, rayon=c.get("rayon", 22.0))
    P = reechantillonner(lisser(lisser(P, 7), 7), c.get("pas", 4.0))
    info["chemins"][c["nom"]] = vers3(P).round(3).tolist()
    print("chemin", c["nom"], len(P), "points", round(float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())), "mm")
for n, cs in conf.get("reperes", {}).items():
    V, _ = assembler(fichiers(cs)); c3 = vers3(V)
    info["reperes"][n] = {"centre": c3.mean(0).round(2).tolist(), "min": c3.min(0).round(2).tolist(), "max": c3.max(0).round(2).tolist()}

open(sortie + ".bin", "wb").write(b"".join(blocs))
json.dump({"source": "BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 JP — allégé et recadré",
           "unite": "cm ; positions Int16 / 100 ; dist Uint16 / 100 (cm) ; terr Uint16 (numéro)",
           "groupes": entetes, **info}, open(sortie + ".json", "w", encoding="utf-8"), ensure_ascii=False)
print("total", off // 1024, "Ko")
