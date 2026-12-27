"""Assemble les pièces BodyParts3D (CC BY-SA 2.1 JP) d'une région en un seul fichier léger.
Usage : python -I construire.py <dossier_bp3d> <sortie_sans_extension>"""
import sys, os, json, struct
import numpy as np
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
 ("poumon_d", ["right lung"], 3.2, 999), ("poumon_g", ["left lung"], 3.2, 999),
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
deja, entetes, blocs, off = set(), [], [], 0
for nom, cs, cell, xmax in GROUPES:
    fjs = [f for f in sorted({f for c in cs for f in by.get(c, [])}) if f not in deja]; deja.update(fjs)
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
