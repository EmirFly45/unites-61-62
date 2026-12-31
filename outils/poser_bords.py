"""Écrit dans une page maquette la ligne « bords: [...] » trouvée par outils/placer_noms.js.
Usage : python outils/poser_bords.py maquette/xxx-3d.html 'bords: [["g", 0.25], null, ...]'"""
import re, sys
p, ligne = sys.argv[1], sys.argv[2]
assert (ligne.startswith("bords: [") or ligne.startswith("recul: ")) and ligne.endswith("]")
s = open(p, encoding="utf-8").read()
if re.search(r"bords: \[(?:\[|null)", s):
    s, n = re.subn(r"(?:recul: [0-9.]+, )?bords: \[(?:\[[^\]]*\]|null|, )*\]", lambda _: ligne, s, count=1)
else:
    assert s.count("creer({") == 1, p
    s = s.replace("creer({", "creer({ " + ligne + ",", 1)
open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok", p)
