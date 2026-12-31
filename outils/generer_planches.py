"""Animations des opérations sur des planches d'anatomie professionnelles.

Planches : Servier Medical Art (https://smart.servier.com), licence CC BY 4.0, rangées dans data/pocket/planches/.
Les planches ne sont pas modifiées : les noms, les flèches du sang, les greffons, les prothèses et les repères
sont ajoutés par-dessus, en SVG. Les coordonnées sont celles des pixels de chaque planche.

Le même cœur sert partout :
- coeur-coupe.png (coupe frontale, tissu de conduction) : anatomie, cycle et rythmes, HeartMate ;
- coeur-face.png (vue de face, artères coronaires) : pontage, coronarographie, Bentall, Tirone David, greffe.

Un élément visible seulement à certaines étapes est dans un <g data-e="1-3"> (voir js/animation.js).
Le texte des étapes est dans data/pocket/interventions.json.

Usage, depuis la racine du projet :
  python outils/generer_animations.py   (anciens dessins ; toutes les fiches sont maintenant refaites sur planches)
  python outils/generer_planches.py     (remplace les fiches refaites sur planches)
"""
import os

SORTIE = os.path.join("data", "pocket", "animations")
PL = "data/pocket/planches/"
CREDIT = "Illustrations : Servier Medical Art, CC BY 4.0, adaptées"

ROUGE = "#d32f2f"; VERT = "#2e7d32"; BLEU_FLUX = "#1e56c8"; ROUGE_FLUX = "#d32f2f"
GRIS = "#546e7a"; VEINE_FONCE = "#1e3f91"; SANG_FONCE = "#7f1010"
TRAIT = "#3b3b3b"


# ------------------------------------------------------------------ outils
def g(etapes, contenu, extra=""):
    e = f' data-e="{etapes}"' if etapes else ""
    return f"<g{e}{extra}>{contenu}</g>"


def image(fichier, x=0, y=0, l=None, h=None, extra=""):
    return f'<image href="{PL}{fichier}" x="{x}" y="{y}" width="{l}" height="{h}" preserveAspectRatio="none"{extra}/>'


def chemin(d, couleur, largeur, extra=""):
    return (f'<path d="{d}" fill="none" stroke="{couleur}" stroke-width="{largeur}" '
            f'stroke-linecap="round" stroke-linejoin="round"{extra}/>')


class Dessin:
    """Un dessin : taille du texte et des traits proportionnelle à la planche."""

    def __init__(self, vb, t, tn=None):
        self.vb = vb          # (x, y, largeur, hauteur)
        self.t = t            # taille de référence (traits, globules)
        self.tn = tn or t     # taille du texte des noms et de la phrase du bas

    def texte(self, x, y, txt, ancre="middle", couleur="#263238", taille=None, gras=True):
        tl = taille or self.t
        return (f'<text x="{x}" y="{y}" text-anchor="{ancre}" style="font:{600 if gras else 400} {tl}px system-ui,Segoe UI,Arial,sans-serif;'
                f'fill:{couleur};paint-order:stroke;stroke:#fff;stroke-width:{tl * 0.32:.1f}px;stroke-linejoin:round">{txt}</text>')

    def nom(self, x, y, txt, cible=None, ancre="start", couleur="#263238"):
        """Nom (lignes séparées par |) relié à sa structure par un trait fin."""
        t = self.tn
        lignes = txt.split("|")
        h = t * 1.18
        larg = max(len(l) for l in lignes) * t * 0.56
        x0 = x if ancre == "start" else x - larg if ancre == "end" else x - larg / 2
        y0, y1 = y - t * 0.8, y + (len(lignes) - 1) * h + t * 0.25
        s = ""
        if cible:
            cx, cy = cible
            px = x0 - 3 if cx < x0 else x0 + larg + 3 if cx > x0 + larg else cx
            if x0 <= cx <= x0 + larg:
                py = y0 - 3 if cy < y0 else y1 + 3
            else:
                py = min(max(cy, y0 + 2), y1 - 2)
            s += (f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{cx}" y2="{cy}" stroke="#fff" stroke-width="{t * 0.22:.1f}" opacity=".9"/>'
                  f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{cx}" y2="{cy}" stroke="#37474f" stroke-width="{t * 0.09:.1f}"/>'
                  f'<circle cx="{cx}" cy="{cy}" r="{t * 0.2:.1f}" fill="#263238" stroke="#fff" stroke-width="{t * 0.08:.1f}"/>')
        for i, l in enumerate(lignes):
            s += self.texte(x, round(y + i * h, 1), l, ancre, couleur, t)
        return s

    def noms(self, etapes, *items):
        return g(etapes, "".join(items), ' class="noms"')

    def legende(self, etapes, txt, couleur="#263238"):
        """Phrase courte en bas du dessin."""
        x, y, l, h = self.vb
        tl = self.tn * 1.05
        lignes = [txt]
        if self.tn != self.t and len(txt) * tl * 0.52 > l * 0.94 and " " in txt:   # trop longue : deux lignes
            m = len(txt) // 2
            coupe = min((i for i, c in enumerate(txt) if c == " " and txt[i + 1:i + 2] != ":"), key=lambda i: abs(i - m))
            lignes = [txt[:coupe], txt[coupe + 1:]]
        bas = y + h - self.tn * 1.9
        s = "".join(self.texte(x + l / 2, round(bas - (len(lignes) - 1 - i) * tl * 1.2, 1), li, "middle", couleur, tl)
                    for i, li in enumerate(lignes))
        return g(etapes, s, ' class="fixe"')

    def signal(self, x, y, r, couleur=ROUGE):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{couleur}" stroke-width="{self.t * 0.28:.1f}" class="signal"/>'

    def chevrons(self, d, couleur, n=3, dur=1.6, taille=1.0, frein=False):
        """Sang qui circule : un courant léger le long du trajet et des globules qui avancent dedans
        (4 globules par « flèche » d'avant, un peu décalés de part et d'autre du centre du vaisseau).
        frein=True : ils ralentissent en arrivant au bout (obstacle)."""
        ralenti = ' keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines="0 0 .35 1"' if frein else ""
        k = self.t / 8.5 * taille
        fonce = "#0d2d74" if couleur == BLEU_FLUX else "#6d0c0c"
        clair = "#8fb0f0" if couleur == BLEU_FLUX else "#ff8a80"
        nb = n * 5
        s = (f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{7.5 * k:.1f}" stroke-linecap="round" opacity=".35"/>'
             f'<path d="{d}" fill="none" stroke="{couleur}" stroke-width="{5.5 * k:.1f}" stroke-linecap="round" opacity=".22"/>')
        for i in range(nb):
            dec = ((i * 37) % 9 - 4) / 4 * 2.0 * k          # écart au centre du vaisseau (toujours le même, pas de hasard)
            r = (2.8 + ((i * 53) % 5) * 0.14) * k
            t0 = (i + ((i * 29) % 7 - 3) * 0.13) * dur / nb   # départs un peu irréguliers, comme un vrai courant
            ang = (i * 71) % 40 - 20
            glob = (f'<ellipse rx="{r + 0.7 * k:.2f}" ry="{r * 0.62 + 0.7 * k:.2f}" fill="#fff" opacity=".85"/>'
                    f'<ellipse rx="{r:.2f}" ry="{r * 0.62:.2f}" fill="{couleur}" stroke="{fonce}" stroke-width="{0.45 * k:.2f}"/>'
                    f'<ellipse rx="{r * 0.45:.2f}" ry="{r * 0.25:.2f}" fill="{fonce}" opacity=".35"/>'
                    f'<ellipse cx="{-r * 0.35:.2f}" cy="{-r * 0.22:.2f}" rx="{r * 0.3:.2f}" ry="{r * 0.14:.2f}" fill="{clair}" opacity=".8"/>')
            s += (f'<g opacity="0"><g transform="translate(0 {dec:.2f}) rotate({ang})">{glob}</g>'
                  f'<animateMotion dur="{dur}s" repeatCount="indefinite" rotate="auto" begin="-{t0 % dur:.2f}s"{ralenti} path="{d}"/>'
                  f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.08;.88;1" dur="{dur}s" repeatCount="indefinite" begin="-{t0 % dur:.2f}s"/></g>')
        return s

    def svg(self, contenu, titre, zoom=None):
        """zoom : {"2,3": (x, y, l, h)} zone agrandie progressivement à ces étapes (voir js/animation.js)."""
        x, y, l, h = self.vb
        credit = self.texte(x + l - self.t * 0.4, y + h - self.t * 0.45, CREDIT, "end", "#78909c", self.t * 0.62, False)
        z = (' data-zoom="' + ";".join(f"{e}:{' '.join(str(v) for v in r)}" for e, r in zoom.items()) + '"') if zoom else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {l} {h}" role="img" aria-label="{titre}"{z}>'
                f'<rect x="{x}" y="{y}" width="{l}" height="{h}" fill="#fff"/>{contenu}<g class="fixe">{credit}</g></svg>')


def tube_servier(d, l, couleur="#e8573f", reflet=True, extra=""):
    """Vaisseau ou greffon dessiné dans le style des planches : contour foncé, couleur, reflet."""
    s = chemin(d, TRAIT, l + 2.4, extra) + chemin(d, couleur, l, extra)
    if reflet:
        s += chemin(d, "#fff", max(0.8, l * 0.18), f' opacity=".55" transform="translate({-l * 0.18:.1f} {-l * 0.12:.1f})"' + extra)
    return s


def etapes_de(e):
    r = set()
    for p in str(e).split(","):
        a, _, b = p.partition("-")
        r.update(range(int(a), int(b or a) + 1))
    return r


class Etiquettes:
    """Noms d'un dessin rangés en deux colonnes (à gauche et à droite de l'anatomie), étape par étape :
    à chaque étape on ne montre que les noms utiles, et ils sont espacés pour ne jamais se chevaucher."""

    def __init__(self, d, nb, xg, xd, haut=None, bas=None):
        self.d, self.nb, self.x = d, nb, {"g": xg, "d": xd}
        x, y, l, h = d.vb
        self.haut = haut if haut is not None else y + d.tn * 0.4
        self.bas = bas if bas is not None else y + h - d.tn * 4.2
        self.items = []

    def ajoute(self, etapes, cote, y, txt, cible=None, couleur="#263238"):
        self.items.append((etapes_de(etapes), cote, y, txt, cible, couleur))
        return self

    def _colonne(self, cote, items):
        t = self.d.tn
        items = sorted(items, key=lambda it: it[2])
        hauteurs = [t * (1.05 + 1.18 * (len(it[3].split("|")) - 1)) for it in items]
        gap = t * 0.7
        hauts = []
        for it, h in zip(items, hauteurs):            # du haut vers le bas : on pousse vers le bas
            h0 = max(it[2] - t * 0.8, self.haut)
            if hauts:
                h0 = max(h0, hauts[-1][0] + hauts[-1][1] + gap)
            hauts.append([h0, h])
        limite = self.bas
        for k in range(len(hauts) - 1, -1, -1):      # puis du bas vers le haut si ça déborde
            if hauts[k][0] + hauts[k][1] > limite:
                hauts[k][0] = limite - hauts[k][1]
            limite = hauts[k][0] - gap
        ancre = "end" if cote == "g" else "start"
        return "".join(self.d.nom(self.x[cote], round(h0 + t * 0.8, 1), it[3], it[4], ancre, it[5])
                       for it, (h0, _) in zip(items, hauts))

    def rendu(self):
        groupes = []
        for n in range(1, self.nb + 1):
            vis = [it for it in self.items if n in it[0]]
            c = "".join(self._colonne(cote, [it for it in vis if it[1] == cote]) for cote in ("g", "d"))
            if groupes and groupes[-1][0] == c and groupes[-1][2] == n - 1:
                groupes[-1][2] = n
            else:
                groupes.append([c, n, n])
        return "".join(self.d.noms(f"{a}-{b}" if b > a else str(a), c) for c, a, b in groupes if c)


TN = 18   # taille des noms sur les grands dessins du cœur (≈ 10 px sur un téléphone)

# ================================================================== CŒUR EN COUPE (coeur-coupe.png, 383 x 460)
CP = {"l": 383, "h": 460}
CP_FLUX = {
    "vcs": "M80 62 L80 150 L80 228",
    "vci": "M112 456 L108 400 L90 318",
    "odvd": "M78 262 C96 282 116 304 150 352",
    "vdap": "M172 376 C196 330 206 270 204 200 C208 150 236 126 300 118",
    "vpog": "M344 184 L300 196 L262 210",
    "ogvg": "M258 214 C252 246 256 280 296 362",
    "vgao": "M300 380 C272 330 220 280 180 236 C152 196 146 150 150 100 C156 50 196 22 252 22",
}
CP_REP = {"sa": (72, 211), "nav": (120, 255), "tricuspide": (112, 300), "mitrale": (246, 276), "aortique": (176, 232),
          "od": (78, 262), "vd": (160, 384), "og": (252, 206), "vg": (296, 360), "septum": (228, 366),
          "apex": (330, 440), "vcs": (80, 70), "vci": (112, 440), "aorte": (150, 120), "ap": (262, 118),
          "vp": (340, 186)}


COUPE = {
    "vcs": ("g", 40, "veine cave|supérieure", CP_REP["vcs"]),
    "sa": ("g", 120, "nœud|sinusal", CP_REP["sa"]),
    "od": ("g", 170, "oreillette|droite", CP_REP["od"], VEINE_FONCE),
    "nav": ("g", 230, "nœud|auriculo-|ventriculaire", CP_REP["nav"]),
    "tricuspide": ("g", 290, "valve|tricuspide", CP_REP["tricuspide"]),
    "vd": ("g", 350, "ventricule|droit", CP_REP["vd"], VEINE_FONCE),
    "vci": ("g", 420, "veine cave|inférieure", CP_REP["vci"]),
    "aorte": ("d", 20, "aorte", (232, 30), SANG_FONCE),
    "ap": ("d", 72, "tronc|pulmonaire", CP_REP["ap"], VEINE_FONCE),
    "vp": ("d", 130, "veines|pulmonaires", CP_REP["vp"]),
    "og": ("d", 186, "oreillette|gauche", CP_REP["og"], SANG_FONCE),
    "aortique": ("d", 236, "valve|aortique", CP_REP["aortique"]),
    "mitrale": ("d", 286, "valve|mitrale", CP_REP["mitrale"]),
    "septum": ("d", 330, "septum", CP_REP["septum"]),
    "vg": ("d", 372, "ventricule|gauche", CP_REP["vg"], SANG_FONCE),
    "apex": ("d", 420, "pointe|(apex)", CP_REP["apex"]),
}


def noms_coupe(E, etapes, *cles):
    for k in cles or COUPE:
        E.ajoute(etapes, *COUPE[k])
    return E


def coupe_dessin(haut=14):
    return Dessin((-130, -haut, 383 + 262, 460 + 76 + haut - 14), 13, TN)


# Cœur qui bat (SMIL : toutes les étapes partagent la même horloge, la lecture et la pause du lecteur les figent ensemble).
# Un cycle = CYCLE secondes : contraction des oreillettes (0-15 %), contraction des ventricules et éjection (20-45 %),
# puis remplissage (50-100 %). Les volumes de sang des cavités (bleu à droite, rouge à gauche) gonflent et se vident.
CYCLE = 2.4
CAVITES = {
    "od": ((80, 262), "M45 215 C55 195 95 190 115 205 C122 240 118 290 108 320 C90 335 55 330 45 305 C38 275 40 240 45 215 Z", "or"),
    "vd": ((150, 335), "M100 300 C120 275 160 265 200 270 C215 300 205 340 190 370 C160 395 110 390 80 365 C78 340 85 318 100 300 Z", "ve"),
    "og": ((258, 205), "M195 180 C220 160 290 158 320 175 C330 200 320 230 300 240 C260 248 215 240 198 222 Z", "or"),
    "vg": ((275, 320), "M225 240 C255 230 290 240 300 270 C315 310 320 360 300 395 C285 405 265 395 255 370 C240 330 225 290 225 240 Z", "ve"),
}
RYTHME = {"or": ("1;0.7;0.7;0.82;1;1", "0;0.15;0.22;0.5;0.95;1"),
          "ve": ("0.88;1;1;0.6;0.6;0.86;0.88", "0;0.15;0.2;0.45;0.52;0.88;1")}
BLEU_SANG, ROUGE_SANG = "#2f5fd0", "#d32f2f"


def _smil(attr, valeurs, temps):
    return (f'<animate attributeName="{attr}" values="{valeurs}" keyTimes="{temps}" dur="{CYCLE}s" '
            f'repeatCount="indefinite" begin="0s"/>')


def _cavite(nom, remplir=True, contour=False):
    (cx, cy), d, sorte = CAVITES[nom]
    v, k = RYTHME[sorte]
    coul = BLEU_SANG if nom in ("od", "vd") else ROUGE_SANG
    forme = (f'<path d="{d}" transform="translate({-cx} {-cy})" fill="{coul}" fill-opacity=".5" stroke="{coul}" stroke-width="1.2"/>'
             if remplir else
             f'<path d="{d}" transform="translate({-cx} {-cy})" fill="none" stroke="#ffd54f" stroke-width="3.2" stroke-dasharray="7 5"/>')
    return (f'<g transform="translate({cx} {cy})"><g>{forme}'
            f'<animateTransform attributeName="transform" type="scale" values="{v}" keyTimes="{k}" dur="{CYCLE}s" repeatCount="indefinite" begin="0s"/>'
            f'</g></g>')


def _jet(d, coul, larg, phase):
    """Sang qui s'écoule en volume : une colonne colorée qui n'apparaît que pendant sa phase du cycle,
    avec des reflets qui avancent dans le sens du courant."""
    op = {"continu": ("0.7;0.7", "0;1"),
          "remplissage": ("0;0.85;0.85;0;0;0.55;0.55;0", "0;0.03;0.17;0.2;0.52;0.56;0.95;1"),
          "ejection": ("0;0;0.95;0.95;0;0", "0;0.2;0.23;0.45;0.5;1")}[phase]
    return (f'<g opacity="0">{_smil("opacity", *op)}'
            f'{chemin(d, coul, larg, " opacity=.9")}'
            f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{larg * 0.35:.1f}" stroke-linecap="round" stroke-dasharray="5 16" opacity=".75">'
            f'<animate attributeName="stroke-dashoffset" values="0;-42" dur=".5s" repeatCount="indefinite"/></path></g>')


JETS = {
    "vcs": ("M80 110 L80 225", BLEU_SANG, 11, "continu"),
    "vci": ("M108 440 L95 330", BLEU_SANG, 11, "continu"),
    "odvd": ("M88 272 C102 292 120 318 140 345", BLEU_SANG, 15, "remplissage"),
    "vdap": (CP_FLUX["vdap"], BLEU_SANG, 13, "ejection"),
    "vpog": ("M344 186 L300 196 L262 210", ROUGE_SANG, 11, "continu"),
    "ogvg": ("M252 222 C254 252 262 290 284 338", ROUGE_SANG, 15, "remplissage"),
    "vgao": (CP_FLUX["vgao"], ROUGE_SANG, 13, "ejection"),
}


def anatomie_coeur():
    d = coupe_dessin(40)
    # tout le cœur se serre légèrement quand les ventricules se contractent
    serre = ('<animateTransform attributeName="transform" type="scale" values="1;1;0.975;0.975;1;1" '
             f'keyTimes="0;0.2;0.32;0.45;0.55;1" dur="{CYCLE}s" repeatCount="indefinite" begin="0s"/>')
    coeur = image("coeur-coupe.png", 0, 0, 383, 460) + "".join(_cavite(n) for n in CAVITES)
    s = f'<g transform="translate(200 300)"><g>{serre}<g transform="translate(-200 -300)">{coeur}'
    jets = lambda *ks: "".join(_jet(*JETS[k]) for k in ks)
    s += g("1,8", jets(*JETS))
    s += g("2", jets("vcs", "vci") + _cavite("od", False))
    s += g("3", jets("odvd") + _cavite("od", False) + _cavite("vd", False) + d.signal(*CP_REP["tricuspide"], 18))
    s += g("4", jets("vdap") + _cavite("vd", False) + d.signal(*CP_REP["ap"], 22, VEINE_FONCE))
    s += g("5", jets("vpog") + _cavite("og", False))
    s += g("6", jets("ogvg") + _cavite("og", False) + _cavite("vg", False) + d.signal(*CP_REP["mitrale"], 18))
    s += g("7", jets("vgao") + _cavite("vg", False) + d.signal(*CP_REP["aortique"], 16))
    s += "</g></g></g>"
    E = Etiquettes(d, 8, -6, 389, haut=-4)
    noms_coupe(E, "1,8")
    noms_coupe(E, "2", "vcs", "vci", "od")
    noms_coupe(E, "3", "od", "tricuspide", "vd")
    noms_coupe(E, "4", "vd", "ap")
    noms_coupe(E, "5", "vp", "og")
    noms_coupe(E, "6", "og", "mitrale", "vg")
    noms_coupe(E, "7", "vg", "aortique", "aorte")
    s += E.rendu()
    # phase du cycle, écrite en haut à gauche, qui change avec le battement
    phases = [("1. les oreillettes se contractent", "1;1;0;0", "0;0.17;0.2;1"),
              ("2. les ventricules se contractent : éjection", "0;0;1;1;0;0", "0;0.19;0.2;0.47;0.5;1"),
              ("3. le cœur se relâche et se remplit", "0;0;1;1", "0;0.49;0.5;1")]
    for txt, v, k in phases:
        s += f'<g opacity="0">{_smil("opacity", v, k)}{d.texte(-124, -18, txt, "start", "#b71c1c", d.tn * 0.9)}</g>'
    s += d.legende("1", "bleu : sang pauvre en oxygène · rouge : sang riche en oxygène")
    s += d.legende("2", "les veines caves remplissent l'oreillette droite", VEINE_FONCE)
    s += d.legende("3", "l'oreillette droite se vide dans le ventricule droit", VEINE_FONCE)
    s += d.legende("4", "le ventricule droit éjecte le sang vers les poumons", VEINE_FONCE)
    s += d.legende("5", "retour des poumons dans l'oreillette gauche", SANG_FONCE)
    s += d.legende("6", "l'oreillette gauche se vide dans le ventricule gauche", SANG_FONCE)
    s += d.legende("7", "le ventricule gauche éjecte le sang dans l'aorte", SANG_FONCE)
    s += d.legende("8", "la circulation complète, à chaque battement")
    return d.svg(s, "Anatomie du cœur et trajet du sang")


def heartmate():
    d = coupe_dessin()
    # pompe à la pointe du VG, tube de sortie vers l'aorte ascendante, câble vers le contrôleur
    pompe = (f'<g transform="translate(332 446) rotate(-38)">'
             f'<rect x="-9" y="-30" width="18" height="26" rx="4" fill="#90a4ae" stroke="{TRAIT}" stroke-width="2"/>'
             f'<circle cx="0" cy="12" r="25" fill="#b0bec5" stroke="{TRAIT}" stroke-width="2.4"/>'
             f'<circle cx="0" cy="12" r="15" fill="#eceff1" stroke="#78909c" stroke-width="1.6"/>'
             f'<circle cx="-7" cy="4" r="4" fill="#fff" opacity=".8"/></g>')
    greffon = "M356 470 C430 462 440 330 420 250 C400 176 340 120 282 70 C244 40 200 62 174 118"
    gref = (chemin(greffon, TRAIT, 13, ' pathLength="1" class="trace"') + chemin(greffon, "#cfd8dc", 10.5, ' pathLength="1" class="trace"')
            + chemin(greffon, "#90a4ae", 10.5, ' stroke-dasharray="1.6 4.2" pathLength="1" class="trace" opacity=".8"'))
    cable = "M318 470 C280 506 120 506 -40 470"
    s = image("coeur-coupe.png", 0, 0, 383, 460, ' style="filter:saturate(.75)"')
    E = Etiquettes(d, 5, -6, 389)
    noms_coupe(E, "1", "aorte", "od", "vd", "og", "vg", "apex")
    s += g("1", d.chevrons("M300 380 C272 330 220 280 180 236 C152 196 146 150 150 100", ROUGE_FLUX, 2, 3.4) + d.signal(*CP_REP["vg"], 40, SANG_FONCE))
    s += d.legende("1", "le ventricule gauche est dilaté et pompe trop faiblement", SANG_FONCE)
    s += g("3-5", gref)
    s += g("2-5", pompe)
    s += g("3-5", d.chevrons("M300 400 L322 432", ROUGE_FLUX, 2, 1.0) + d.chevrons(greffon, ROUGE_FLUX, 5, 3)
           + d.chevrons("M170 120 C156 80 176 40 210 26 L252 22", ROUGE_FLUX, 2, 1.4))
    E.ajoute("2-5", "d", 420, "pompe|(HeartMate)", (346, 452)).ajoute("2-5", "g", 160, "aorte|ascendante", (152, 150), SANG_FONCE)
    E.ajoute("2-5", "d", 250, "ventricule|gauche", CP_REP["vg"], SANG_FONCE)
    E.ajoute("3-5", "d", 330, "tube vers|l'aorte", (432, 330))
    s += g("4-5", chemin(cable, "#263238", 3.5, ' pathLength="1" class="trace"')
           + '<rect x="-104" y="452" width="64" height="32" rx="6" fill="#eceff1" stroke="#263238" stroke-width="2"/>'
           + '<rect x="-104" y="400" width="26" height="34" rx="4" fill="#ffcc80" stroke="#8d6e63" stroke-width="1.6"/>'
           + '<rect x="-70" y="400" width="26" height="34" rx="4" fill="#ffcc80" stroke="#8d6e63" stroke-width="1.6"/>')
    s += d.noms("4-5", d.nom(-72, 388, "batteries", None, "middle"), d.nom(-72, 506, "contrôleur", None, "middle"))
    E.ajoute("4-5", "g", 300, "câble à|travers|la peau", (10, 490))
    s += E.rendu()
    s += d.legende("2", "pompe fixée à la pointe du ventricule gauche")
    s += d.legende("3", "le sang passe du ventricule à l'aorte par la pompe")
    s += d.legende("5", "la pompe aide le cœur en continu", VERT)
    return d.svg(s, "Assistance ventriculaire gauche HeartMate")


# ================================================================== CŒUR DE FACE (coeur-face.png, 389 x 510)
CF = {
    "cd": "M150 247 C140 280 128 320 118 352 C104 386 98 416 108 446 L123 458",
    "cd_vd": "M128 348 C150 366 166 392 174 420 C180 440 180 460 180 473",
    "ivi": "M237 253 C250 266 266 284 282 304 C300 328 318 356 324 380 C328 410 318 450 310 493",
    "cx": "M246 262 C266 276 300 282 326 283 C340 282 352 280 357 280",
    "diag": "M323 373 C340 392 362 414 387 447",
    "diag2": "M328 405 C340 424 354 452 370 478",
}
CF_REP = {"tc": (196, 244), "ivi": (286, 310), "cx": (300, 281), "cd": (128, 330), "diag": (350, 402),
          "vd": (210, 380), "vg": (350, 340), "od": (60, 300), "aorte": (140, 120), "ap": (210, 150),
          "vcs": (78, 70), "vci": (80, 480), "aur_g": (280, 200), "racine": (150, 225)}
PLAQUE = (282, 304)


FACE = {
    "vcs": ("g", 40, "veine cave|supérieure", CF_REP["vcs"]),
    "aorte": ("g", 110, "aorte|ascendante", CF_REP["aorte"], SANG_FONCE),
    "od": ("g", 196, "oreillette|droite", CF_REP["od"], VEINE_FONCE),
    "cd": ("g", 280, "coronaire|droite", CF_REP["cd"]),
    "vd": ("g", 400, "ventricule|droit", CF_REP["vd"], VEINE_FONCE),
    "vci": ("g", 470, "veine cave|inférieure", CF_REP["vci"]),
    "tp": ("d", 60, "tronc|pulmonaire", CF_REP["ap"], VEINE_FONCE),
    "aur": ("d", 160, "auricule|gauche", CF_REP["aur_g"]),
    "tc": ("d", 216, "tronc|commun", CF_REP["tc"]),
    "cx": ("d", 270, "circonflexe", CF_REP["cx"]),
    "iva": ("d", 316, "IVA", CF_REP["ivi"]),
    "diag": ("d", 380, "diagonale", CF_REP["diag"]),
    "vg": ("d", 470, "ventricule|gauche", (360, 430), SANG_FONCE),
}
CORONAIRES = ("aorte", "cd", "vd", "tc", "cx", "iva", "diag", "vg")


def noms_face(E, etapes, *cles):
    for k in cles or FACE:
        E.ajoute(etapes, *FACE[k])
    return E


def face_dessin(bas=84):
    return Dessin((-122, -12, 389 + 250, 510 + bas), 13, TN)


def etiquettes_face(d, nb):
    return Etiquettes(d, nb, -6, 395)


def flux_coronaires(d, ivi=True):
    s = d.chevrons(CF["cd"], ROUGE_FLUX, 3, 2.2, .8) + d.chevrons(CF["cx"], ROUGE_FLUX, 2, 1.8, .8)
    if ivi:
        s += d.chevrons(CF["ivi"], ROUGE_FLUX, 4, 2.6, .8) + d.chevrons(CF["diag"], ROUGE_FLUX, 2, 1.6, .8)
    return s


TERR_IVA = "M240 262 C262 276 296 300 326 330 C356 362 384 404 386 452 C376 480 346 496 318 500 C300 470 296 430 290 392 C280 350 262 310 244 286 Z"


def pontage_coronarien():
    d = face_dessin()
    s = image("coeur-face.png", 0, 0, 389, 510)
    E = etiquettes_face(d, 5)
    noms_face(E, "1", *CORONAIRES)
    noms_face(E, "2", "aorte", "tc", "iva")
    noms_face(E, "4-5", "aorte", "iva")
    s += g("1", flux_coronaires(d))
    s += d.legende("1", "coronaire droite, tronc commun → IVA et circonflexe")
    s += g("2-4", f'<path d="{TERR_IVA}" fill="#6d6d6d" opacity=".38" class="signal"/>')
    plaque = (f'<ellipse cx="{PLAQUE[0]}" cy="{PLAQUE[1]}" rx="6" ry="9" transform="rotate(-38 {PLAQUE[0]} {PLAQUE[1]})" '
              f'fill="#f7d774" stroke="#8a6d00" stroke-width="1.6"/>')
    s += g("2-5", plaque + d.chevrons("M237 253 C248 264 260 278 274 294", ROUGE_FLUX, 2, 1.2, .8)
           + d.chevrons(CF["cd"], ROUGE_FLUX, 3, 2.2, .8) + d.chevrons(CF["cx"], ROUGE_FLUX, 2, 1.8, .8))
    E.ajoute("2-5", "d", 350, "plaque", (PLAQUE[0] + 4, PLAQUE[1] + 6), ROUGE)
    s += d.legende("2", "le territoire de l'IVA manque d'oxygène (ischémie)", ROUGE)
    # greffons possibles
    s += g("3", '<rect x="-118" y="190" width="110" height="290" rx="10" fill="#fff" stroke="#b0bec5" stroke-width="1.5"/>'
           + tube_servier("M-104 224 Q-63 214 -22 224", 7) + "".join(d.texte(-63, 256 + 19 * i, t, "middle", "#bf360c", 16) for i, t in enumerate(("artère", "thoracique", "interne")))
           + tube_servier("M-104 360 Q-63 350 -22 360", 7, "#7fa7d6") + "".join(d.texte(-63, 392 + 19 * i, t, "middle", "#1e4f8a", 16) for i, t in enumerate(("veine", "saphène")))
           + d.texte(-63, 462, "greffons", "middle", "#546e7a", 15))
    s += d.legende("3", "greffons possibles : artère thoracique interne, artère radiale, veine saphène")
    # artère thoracique interne gauche (née de l'artère sous-clavière gauche) jusqu'à l'IVA après la plaque
    pont = "M216 7 C248 -8 332 40 359 114 C384 182 372 250 346 296 C334 316 322 330 306 344"
    s += g("4-5", tube_servier(pont, 6.5, "#e8573f", False, ' pathLength="1" class="trace"')
           + '<circle cx="306" cy="344" r="6.5" fill="none" stroke="#263238" stroke-width="1.6" stroke-dasharray="2 2"/>')
    E.ajoute("4-5", "d", 120, "artère|thoracique|interne", (372, 150), "#bf360c")
    s += d.legende("4", "anastomose : le greffon est cousu sur l'IVA après la plaque")
    s += g("5", f'<path d="{TERR_IVA}" fill="#ffe082" opacity=".28"/>'
           + d.chevrons(pont, ROUGE_FLUX, 5, 3, .8) + d.chevrons("M306 344 C318 360 324 372 324 380 C328 410 318 450 310 493", ROUGE_FLUX, 3, 1.8, .8)
           + d.chevrons(CF["diag"], ROUGE_FLUX, 2, 1.6, .8))
    s += d.legende("5", "le sang contourne la plaque : la paroi antérieure est de nouveau irriguée", VERT)
    s += E.rendu()
    return d.svg(s, "Pontage aorto-coronarien")


def couper_cubique(p, t):
    """Coupe une courbe de Bézier cubique en t (de Casteljau) : renvoie les deux moitiés."""
    m = lambda a, b: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    a, b, c = m(p[0], p[1]), m(p[1], p[2]), m(p[2], p[3])
    ab, bc = m(a, b), m(b, c)
    x = m(ab, bc)
    return (p[0], a, ab, x), (x, bc, c, p[3])


def cubique(p, debut=True):
    f = lambda q: f"{q[0]:.1f} {q[1]:.1f}"
    return (f"M{f(p[0])} " if debut else "") + f"C{f(p[1])} {f(p[2])} {f(p[3])}"


def point_cubique(p, t):
    u = 1 - t
    x = u**3 * p[0][0] + 3 * u * u * t * p[1][0] + 3 * u * t * t * p[2][0] + t**3 * p[3][0]
    y = u**3 * p[0][1] + 3 * u * u * t * p[1][1] + 3 * u * t * t * p[2][1] + t**3 * p[3][1]
    return x, y


def artere_stenosee(segments, largeur, n=60):
    """Contour (rempli) d'une artère dont la largeur varie : largeur(s) -> (demi-largeur côté gauche, côté droit), s de 0 à 1
    sur l'ensemble des segments cubiques. Permet un rétrécissement progressif et excentré (plaque d'un seul côté)."""
    pts = []
    for k, seg in enumerate(segments):
        for i in range(n + (1 if k == len(segments) - 1 else 0)):
            pts.append(point_cubique(seg, i / n))
    gauche, droite = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = (dx * dx + dy * dy) ** .5 or 1
        nx, ny = -dy / l, dx / l
        wg, wd = largeur(i / (len(pts) - 1))
        gauche.append((x + nx * wg, y + ny * wg)); droite.append((x - nx * wd, y - ny * wd))
    f = lambda q: f"{q[0]:.1f} {q[1]:.1f}"
    return "M" + " L".join(f(q) for q in gauche + droite[::-1]) + " Z"


GRIS_RADIO = "#b1b1b1"


def coronarographie():
    """Texte validé : data/pocket/interventions.json (coronarographie).
    Vue radiologique (étapes 5-6) d'après une vraie coronarographie : Alextogus, « Coronarographie.gif »,
    Wikimedia Commons, CC BY-SA 4.0 : le coeur n'est qu'une ombre grise, le cathéter et les artères
    remplies de produit de contraste sont foncés, seule la coronaire injectée (ici la gauche) apparaît."""
    d = face_dessin()
    s = image("coeur-face.png", 0, 0, 389, 510)
    E = etiquettes_face(d, 7)
    noms_face(E, "1", *CORONAIRES)
    noms_face(E, "3-4", "aorte", "tc")
    s += g("1", flux_coronaires(d))
    # étape 2 : la voie par l'aine sur le corps entier
    s += g("2", '<rect x="-122" y="-12" width="639" height="566" fill="#fff"/>' + image("catheterisme.png", 20, -10, 346, 528))
    s += d.legende("2", "cathéter par l'artère du poignet ou de l'aine, jusqu'à l'aorte")
    # étapes 5-6 : écran de radiographie (ombre grise du coeur)
    s += g("5-7", f'<rect x="-122" y="-12" width="639" height="566" fill="{GRIS_RADIO}"/>' + image("coeur-face-radio.png", 0, 0, 389, 510))
    cath = "M300 -12 C276 6 236 4 200 6 C160 10 132 40 130 96 C128 150 134 200 150 232 C158 240 170 244 186 244"
    s += g("3-4", chemin(cath, "#fff", 7, ' pathLength="1" class="trace"') + chemin(cath, "#455a64", 3.6, ' pathLength="1" class="trace"'))
    s += g("5-7", chemin(cath, "#2b2b2b", 3.6))
    E.ajoute("3-6", "d", 20, "cathéter", (240, 4))
    s += g("3", d.signal(186, 244, 12))
    s += d.legende("3", "le bout du cathéter est à l'entrée de la coronaire gauche")
    # étape 4 : le produit de contraste est poussé dans le cathéter puis entre dans le tronc commun
    bolus = "".join(
        f'<g><rect x="-7" y="-2.4" width="14" height="4.8" rx="2.4" fill="#1b1b1b" stroke="#fff" stroke-width="1.2"/>'
        f'<animateMotion dur="2.4s" repeatCount="indefinite" rotate="auto" begin="-{i * 0.6:.1f}s" path="{cath}"/></g>'
        for i in range(4))
    s += g("4", chemin(cath, "#1b1b1b", 3.6, ' pathLength="1" class="trace"') + bolus
           + chemin("M186 244 L237 253", "#1b1b1b", 5.5, ' pathLength="1" class="trace"'))
    E.ajoute("4", "d", 100, "produit de|contraste", (200, 6), "#1b1b1b")
    s += d.legende("4", "le produit de contraste est poussé dans le cathéter jusqu'à la coronaire")
    # étapes 5-6 : les artères remplies de produit apparaissent en noir, avec le rétrécissement de l'IVA
    iva1 = ((237, 253), (250, 266), (266, 284), (282, 304))
    iva2 = ((282, 304), (300, 328), (318, 356), (324, 380))
    avant, col1 = couper_cubique(iva1, .78)
    col2, apres = couper_cubique(iva2, .22)
    reste_iva = "C328 410 318 450 310 493"
    noir = "#161616"

    def arteres(extra=""):
        return (chemin("M186 244 L237 253", noir, 5.5, extra)
                + chemin(cubique(avant), noir, 4.6, extra)
                + chemin(cubique(col1) + " " + cubique(col2, False), noir, 1.6, extra)
                + chemin(cubique(apres) + " " + reste_iva, noir, 4.2, extra)
                + chemin(CF["cx"], noir, 4.2, extra) + chemin(CF["diag"], noir, 3, extra) + chemin(CF["diag2"], noir, 2.5, extra))
    s += g("5", arteres(' pathLength="1" class="trace"'))

    def profil(t):
        # 0 -> 0.5 : IVA proximale jusqu'à la plaque (milieu), puis IVA moyenne ; la plaque rétrécit surtout un côté
        lisse = lambda a, b, x: min(1, max(0, (x - a) / (b - a))) ** 2 * (3 - 2 * min(1, max(0, (x - a) / (b - a))))
        creux = lisse(.38, .49, t) * (1 - lisse(.52, .63, t))
        base = 2.3 - 0.2 * t
        return base - 1.95 * creux, base - 1.15 * creux
    iva_noire = (f'<path d="{artere_stenosee([iva1, iva2], profil)}" fill="{noir}"/>'
                 + chemin(reste_iva_complet := "M324 380 " + reste_iva, noir, 4.2))
    autres = (chemin("M186 244 L237 253", noir, 5.5) + chemin(CF["cx"], noir, 4.2)
              + chemin(CF["diag"], noir, 3) + chemin(CF["diag2"], noir, 2.5))
    s += g("6-7", autres + iva_noire)
    E.ajoute("5-6", "d", 216, "tronc|commun", CF_REP["tc"]).ajoute("5-6", "d", 270, "circonflexe", CF_REP["cx"])
    E.ajoute("5-6", "d", 400, "IVA", (318, 350)).ajoute("5-6", "d", 450, "diagonale", (362, 414))
    E.ajoute("5-6", "g", 280, "coronaire|droite (pas|injectée)", CF_REP["cd"])
    s += d.legende("5", "à la radiographie, les artères remplies de produit apparaissent en noir")
    s += g("6", f'<ellipse cx="{PLAQUE[0]}" cy="{PLAQUE[1]}" rx="14" ry="12" fill="none" stroke="{ROUGE}" stroke-width="3" class="signal"/>')
    E.ajoute("6", "d", 330, "zone|rétrécie", (PLAQUE[0] + 10, PLAQUE[1] + 2), ROUGE)
    s += d.legende("6", "un rétrécissement apparaît comme une zone plus étroite", ROUGE)
    # étape 7 : zoom sur le rétrécissement ; le produit (points clairs) ralentit et passe en filet mince
    trajet = cubique(iva1) + " " + cubique(iva2, False)
    passe = "".join(
        f'<circle r="{r}" fill="#fff" opacity=".55"><animateMotion dur="3.2s" repeatCount="indefinite" begin="-{i * 0.4:.1f}s" '
        f'calcMode="linear" keyPoints="0;0.40;0.60;1" keyTimes="0;0.25;0.8;1" path="{trajet}"/></circle>'
        for i, r in enumerate([0.9, 0.6, 0.8, 0.5, 0.9, 0.6, 0.7, 0.5]))
    s += g("7", passe
           + f'<ellipse cx="{PLAQUE[0]}" cy="{PLAQUE[1]}" rx="12" ry="8" transform="rotate(52 {PLAQUE[0]} {PLAQUE[1]})" fill="none" stroke="{ROUGE}" stroke-width="0.9" stroke-dasharray="2 1.4"/>')
    s += d.legende("7", "zoom sur le rétrécissement : la colonne de produit s'amincit", ROUGE)
    s += E.rendu()
    return d.svg(s, "Coronarographie", zoom={"7": (PLAQUE[0] - 52, PLAQUE[1] - 46, 110, 97)})


# --- racine de l'aorte, vue de face
RACINE_CLIP = '<clipPath id="{id}"><ellipse cx="145" cy="214" rx="40" ry="46"/></clipPath>'
TUBE_D = "M143 92 L143 236"


def tube_prothese(d, etapes, valve=False):
    """Tube prothétique (tissu annelé) posé sur l'aorte ascendante."""
    anneaux = "".join(f'<path d="M115 {y} Q143 {y + 6} 171 {y}" fill="none" stroke="#6a9cbc" stroke-width="2.2"/>' for y in range(104, 250, 9))
    s = (f'<rect x="113" y="92" width="60" height="162" rx="12" fill="#b3d4e8" stroke="{TRAIT}" stroke-width="2.2"/>{anneaux}'
         f'<rect x="120" y="98" width="8" height="148" rx="4" fill="#fff" opacity=".45"/>'
         + "".join(f'<line x1="{x}" y1="88" x2="{x}" y2="97" stroke="#263238" stroke-width="1.5"/>' for x in range(117, 172, 7)))
    if valve:
        s += '<ellipse cx="143" cy="252" rx="30" ry="7" fill="#90a4ae" stroke="#263238" stroke-width="2"/>'
    return g(etapes, s)


def racine_aorte(titre, bentall=True):
    d = face_dessin()
    s = image("coeur-face.png", 0, 0, 389, 510)
    E = etiquettes_face(d, 6 if bentall else 5)
    noms_face(E, "1", "aorte", "tc", "vg")
    E.ajoute("1", "g", 280, "coronaire|droite", (150, 250)).ajoute("1-2" if bentall else "1", "g", 220, "racine|de l'aorte", (140, 222), SANG_FONCE)
    dilat = ('<defs>' + RACINE_CLIP.format(id="cr-" + titre[:3]) + '</defs>'
             f'<g clip-path="url(#cr-{titre[:3]})"><g transform="translate(145 214) scale(1.28) translate(-145 -214)">'
             + image("coeur-face.png", 0, 0, 389, 510) + "</g></g>")
    if bentall:
        s += g("2", dilat + d.signal(145, 214, 52))
        s += d.legende("2", "la racine de l'aorte et la valve aortique sont malades", ROUGE)
        s += g("3", '<ellipse cx="145" cy="212" rx="34" ry="40" fill="#fbe9e7" stroke="#8d6e63" stroke-width="2" stroke-dasharray="6 5"/>'
               + '<circle cx="150" cy="252" r="7" fill="#e8573f" stroke="#263238" stroke-width="1.6"/>'
               + '<circle cx="186" cy="244" r="7" fill="#e8573f" stroke="#263238" stroke-width="1.6"/>')
        E.ajoute("3", "g", 220, "racine|et valve|retirées", (128, 212), "#5d4037")
        E.ajoute("3", "d", 236, "coronaires|détachées|(boutons)", (190, 244))
        s += d.legende("3", "la valve et la racine sont retirées, les coronaires détachées")
        s += tube_prothese(d, "4-6", valve=True)
        E.ajoute("4-6", "g", 160, "tube|avec valve", (116, 170), "#1e4f8a")
        s += d.legende("4", "un tube prothétique qui contient une valve est mis en place")
        # boutons recousus à la place des orifices d'origine, juste au-dessus de la valve du tube
        s += g("5-6", tube_servier("M168 242 C176 242 182 244 188 245", 4.2, "#e8573f", False)
               + '<circle cx="150" cy="243" r="6.5" fill="#e8573f" stroke="#263238" stroke-width="1.6"/><circle cx="150" cy="243" r="9.5" fill="none" stroke="#263238" stroke-dasharray="2 2"/>'
               + '<circle cx="167" cy="241" r="6.5" fill="#e8573f" stroke="#263238" stroke-width="1.6"/><circle cx="167" cy="241" r="9.5" fill="none" stroke="#263238" stroke-dasharray="2 2"/>')
        E.ajoute("5", "d", 236, "coronaires|recousues", (172, 238))
        s += d.legende("5", "les coronaires sont refixées sur le tube")
        s += g("6", d.chevrons("M143 252 L143 100", ROUGE_FLUX, 3, 1.6) + flux_coronaires(d))
        s += d.legende("6", "le sang passe par la valve, le tube et les coronaires", VERT)
    else:
        s += g("1", dilat + d.signal(145, 214, 52))
        s += d.legende("1", "racine dilatée : la valve du patient peut être gardée", ROUGE)
        s += g("2", '<ellipse cx="145" cy="212" rx="34" ry="40" fill="#fbe9e7" stroke="#8d6e63" stroke-width="2" stroke-dasharray="6 5"/>'
               + '<path d="M120 236 Q132 222 143 236 Q154 222 166 236" fill="#fff8e1" stroke="#8d6e63" stroke-width="2"/>')
        E.ajoute("2", "g", 236, "valve du|patient|conservée", (143, 232), VERT)
        s += d.legende("2", "la paroi malade est retirée, la valve est gardée")
        s += tube_prothese(d, "3-5")
        E.ajoute("3-5", "g", 160, "tube|prothétique", (116, 170), "#1e4f8a")
        s += d.legende("3", "un tube prothétique est placé autour de la valve")
        s += g("4-5", '<path d="M120 248 Q132 234 143 248 Q154 234 166 248" fill="#fff8e1" stroke="#8d6e63" stroke-width="2"/>'
               + chemin("M116 252 L170 252", "#263238", 2, ' stroke-dasharray="3 3"'))
        E.ajoute("4", "g", 280, "valve fixée|dans|le tube", (143, 248), VERT)
        s += d.legende("4", "la valve du patient est fixée à l'intérieur du tube")
        s += g("5", d.chevrons("M143 252 L143 100", ROUGE_FLUX, 3, 1.6) + flux_coronaires(d))
        s += d.legende("5", "la valve du patient fonctionne dans sa nouvelle racine", VERT)
    s += E.rendu()
    return d.svg(s, titre)


def bentall():
    return racine_aorte("Intervention de Bentall")


def tirone_david():
    return racine_aorte("Intervention de Tirone David", bentall=False)


def greffe_cardiaque():
    d = face_dessin()
    coeur = image("coeur-face.png", 0, 0, 389, 510)
    s = g("1", f'<g class="bat faible" style="filter:saturate(.45) brightness(1.03)"><g transform="translate(200 300) scale(1.08) translate(-200 -300)">{coeur}</g></g>')
    s += d.legende("1", "cœur malade, dilaté, qui pompe mal", "#5d4037")
    boite = ('<rect x="60" y="90" width="270" height="350" rx="20" fill="#e3f2fd" stroke="#64b5f6" stroke-width="3"/>'
             + image("coeur-face.png", 98, 120, 194, 254) + d.texte(195, 398, "cœur du donneur,", "middle", "#1565c0", 17)
             + d.texte(195, 420, "conservé au froid", "middle", "#1565c0", 17))
    s += g("2", boite)
    s += d.legende("2", "le cœur du donneur est prélevé et transporté au froid")
    # étape 3 : on ne garde que les gros vaisseaux et l'arrière des oreillettes
    s += ('<defs><clipPath id="vx"><rect x="0" y="0" width="389" height="162"/>'
          '<rect x="40" y="440" width="90" height="70"/></clipPath></defs>')
    s += g("3", f'<g clip-path="url(#vx)">{coeur}</g>'
           + '<path d="M40 190 C60 160 120 150 200 152 C280 154 340 170 372 230 C392 300 388 420 330 496 C240 510 140 480 110 450 C60 420 40 300 40 190 Z" '
             'fill="none" stroke="#bcaaa4" stroke-width="2.5" stroke-dasharray="7 6"/>')
    E = etiquettes_face(d, 5)
    E.ajoute("3", "g", 110, "aorte", (140, 120), SANG_FONCE).ajoute("3", "d", 60, "artère|pulmonaire", (230, 120), VEINE_FONCE)
    E.ajoute("3", "g", 40, "veine cave|supérieure", (78, 70)).ajoute("3", "g", 470, "veine cave|inférieure", (80, 480))
    s += d.legende("3", "le cœur malade est retiré")
    s += g("4-5", f'<g class="glisse" style="--dx:180px;--dy:40px">{coeur}</g>')
    sutures = [(85, 172), (140, 150), (210, 150), (85, 442)]
    s += g("4", "".join(f'<line x1="{x - 18}" y1="{y}" x2="{x + 18}" y2="{y}" stroke="#212121" stroke-width="3" stroke-dasharray="3 3"/>' for x, y in sutures)
           + d.signal(85, 172, 12) + d.signal(140, 150, 12) + d.signal(210, 150, 12) + d.signal(85, 442, 12))
    s += g("4", '<ellipse cx="236" cy="196" rx="44" ry="17" fill="none" stroke="#212121" stroke-width="2.4" stroke-dasharray="5 4"/>')
    E.ajoute("4", "d", 200, "oreillette|gauche :|suture|en arrière", (262, 204))
    s += d.legende("4", "sutures : veines caves, oreillette gauche, aorte, artère pulmonaire")
    s += g("5", flux_coronaires(d))
    noms_face(E, "5", "aorte", "od", "vd", "tp", "vg")
    s += d.legende("5", "le nouveau cœur bat", VERT)
    s += E.rendu()
    return d.svg(s, "Greffe cardiaque")


# ================================================================== VALVES VUES D'EN HAUT (valves.png, 420 x 378)
VA = {"aortique": (172, 236, 39), "pulmonaire": (199, 311, 39), "mitrale": (276, 140, 0), "tricuspide": (112, 125, 0)}
PROTH_MECA = (278, 137, 58)      # valve mécanique dans valves-protheses.png (position mitrale)
PROTH_BIO = (199, 311, 40)       # bioprothèse dans valves-protheses.png (position pulmonaire)


def piece(fichier, src, dst, cid, taille=(420, 378)):
    """Découpe le disque src=(x,y,r) d'une planche et le pose sur le disque dst=(x,y,r)."""
    sx, sy, sr = src; dx, dy, dr = dst
    k = dr / sr
    return (f'<defs><clipPath id="{cid}"><circle cx="{sx}" cy="{sy}" r="{sr}"/></clipPath></defs>'
            f'<g transform="translate({dx} {dy}) scale({k:.3f}) translate({-sx} {-sy})"><g clip-path="url(#{cid})">'
            + image(fichier, 0, 0, *taille) + "</g></g>")


def trou(x, y, r):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="#5d1015" stroke="#263238" stroke-width="2"/>'
            f'<circle cx="{x}" cy="{y}" r="{r + 3}" fill="none" stroke="#263238" stroke-width="1.6" stroke-dasharray="3 3"/>')


def valves_dessin():
    return Dessin((-14, -14, 420 + 28, 378 + 160), 13)


def noms_valves(d, e=""):
    return d.noms(e, d.nom(60, 404, "valve tricuspide", (100, 150), "middle"),
                  d.nom(360, 404, "valve mitrale", (300, 160), "middle"),
                  d.nom(70, 438, "valve aortique", (150, 250), "middle", SANG_FONCE),
                  d.nom(350, 438, "valve pulmonaire", (226, 322), "middle", VEINE_FONCE))


def bistouri(x, y, angle=-38, k=1.0, cycle=None):
    """Bistouri (lame pointue + manche plat), pointe en (x, y). cycle=(x1, y1, x2, y2) : il glisse le long de l'incision."""
    lame = ('<path d="M0 0 Q7 -8 19 -8 L21 -2.5 L21 0 Z" fill="#eceff1" stroke="#546e7a" stroke-width="0.9" stroke-linejoin="round"/>'
            '<rect x="20" y="-5.5" width="44" height="6" rx="1.4" fill="#78909c" stroke="#455a64" stroke-width="0.8"/>'
            '<path d="M31 -4.2 v3.4 M35 -4.2 v3.4 M39 -4.2 v3.4" stroke="#455a64" stroke-width="0.7"/>')
    corps = f'<g transform="rotate({angle}) scale({k})">{lame}</g>'
    if not cycle:
        return f'<g transform="translate({x} {y})">{corps}</g>'
    x1, y1, x2, y2 = cycle
    tps = 'dur="3.2s" repeatCount="indefinite" keyTimes="0;0.15;0.7;1" calcMode="linear"'
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".8"/>'
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#7f0000" stroke-width="3" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1">'
            f'<animate attributeName="stroke-dashoffset" values="1;1;0;0" {tps}/></line>'
            f'<g><animateMotion path="M{x1} {y1} L{x2} {y2}" keyPoints="0;0;1;1" {tps}/>{corps}</g>')


def remplacement_valve_aortique():
    d = valves_dessin(); A = VA["aortique"]
    s = image("valves.png", 0, 0, 420, 378) + noms_valves(d)
    s += d.texte(210, 468, "les valves vues d'en haut (oreillettes retirées)", "middle", GRIS, 11, False)
    s += g("1", d.signal(A[0], A[1], A[2] + 6))
    s += d.legende("1", "3 sigmoïdes fixées sur un anneau", SANG_FONCE)
    s += g("2", '<rect x="-14" y="-14" width="448" height="392" fill="#fff" opacity=".92"/>' + image("valve-calcifiee.png", 98, 4, 225, 214)
           + image("valves.png", 330, 280, 84, 76) + d.signal(370, 327, 12))
    s += d.noms("2", d.nom(210, 250, "sigmoïdes épaissies et calcifiées", (200, 150), "middle", ROUGE))
    s += d.legende("2", "la valve malade s'ouvre mal (rétrécissement)", ROUGE)
    # étape 3 : le cœur vu de face, l'aorte ouverte au bistouri juste au-dessus de la valve
    k, ox, oy = 0.72, 70, 8
    m = lambda x, y: (round(ox + k * x, 1), round(oy + k * y, 1))
    va = m(145, 247); i1 = m(122, 168); i2 = m(162, 161)
    s += g("3", '<rect x="-14" y="-14" width="448" height="538" fill="#fff"/>' + image("coeur-face.png", ox, oy, round(389 * k, 1), round(510 * k, 1))
           + f'<ellipse cx="{va[0]}" cy="{va[1]}" rx="{17 * k:.1f}" ry="{6 * k:.1f}" fill="#fff8e1" stroke="{SANG_FONCE}" stroke-width="2.2"/>'
           + bistouri(0, 0, -38, 1.25, (i1[0], i1[1], i2[0], i2[1]))
           + d.texte(210, 404, "le cœur vu de face", "middle", GRIS, 11, False))
    s += d.noms("3", d.nom(64, 70, "aorte", m(140, 120), "end", SANG_FONCE),
                d.nom(64, 150, "incision|au bistouri", i1, "end", ROUGE),
                d.nom(64, 230, "valve|aortique", va, "end", SANG_FONCE))
    s += d.legende("3", "le chirurgien ouvre l'aorte juste au-dessus de la valve")
    s += g("4", trou(A[0], A[1], A[2] - 4) + d.signal(A[0], A[1], A[2] + 8))
    s += d.legende("4", "les sigmoïdes malades et le calcaire sont retirés")
    s += g("5-6", piece("valves-protheses.png", PROTH_MECA, (A[0], A[1], A[2]), "pm"))
    s += g("5", '<rect x="146" y="384" width="128" height="74" rx="8" fill="#fff" stroke="#b0bec5"/>'
           + piece("valves-protheses.png", PROTH_MECA, (180, 412, 20), "pm2") + piece("valves-protheses.png", PROTH_BIO, (240, 412, 20), "pb2")
           + d.texte(180, 449, "mécanique", "middle", "#37474f", 10) + d.texte(240, 449, "biologique", "middle", "#37474f", 10))
    s += d.legende("5", "nouvelle valve : mécanique ou biologique")
    s += g("6", d.signal(A[0], A[1], A[2] + 6, VERT))
    s += d.legende("6", "la nouvelle valve s'ouvre et se ferme", VERT)
    return d.svg(s, "Remplacement de la valve aortique")


def ross():
    """Étape 1 : le cœur de face (coeur-face.png réduit) pour repérer les deux valves ; ensuite la vue d'en haut."""
    d = valves_dessin(); A = VA["aortique"]; P = VA["pulmonaire"]
    k, ox, oy = 0.72, 70, 8
    m = lambda x, y: (round(ox + k * x, 1), round(oy + k * y, 1))
    face = ('<rect x="-14" y="-14" width="448" height="538" fill="#fff"/>' + image("coeur-face.png", ox, oy, round(389 * k, 1), round(510 * k, 1)))
    va, vp = m(145, 247), m(192, 249)
    face += (f'<ellipse cx="{va[0]}" cy="{va[1]}" rx="{17 * k:.1f}" ry="{6 * k:.1f}" fill="#fff8e1" stroke="{SANG_FONCE}" stroke-width="2.2"/>'
             f'<ellipse cx="{vp[0]}" cy="{vp[1]}" rx="{26 * k:.1f}" ry="{7 * k:.1f}" fill="#fff8e1" stroke="{VEINE_FONCE}" stroke-width="2.2"/>')
    s = g("1", face)
    s += d.noms("1", d.nom(64, 186, "valve|aortique", va, "end", SANG_FONCE),
                d.nom(360, 226, "valve|pulmonaire", vp, "start", VEINE_FONCE),
                d.nom(64, 70, "aorte", m(140, 120), "end", SANG_FONCE),
                d.nom(360, 60, "tronc|pulmonaire", m(210, 150), "start", VEINE_FONCE),
                d.nom(64, 300, "ventricule|droit", m(210, 380), "end", VEINE_FONCE),
                d.nom(360, 300, "ventricule|gauche", m(350, 340), "start", SANG_FONCE))
    s += g("1", d.texte(210, 404, "le cœur vu de face", "middle", GRIS, 11, False))
    s += d.legende("1", "les deux valves sont à la sortie des ventricules")
    # étapes 2 à 7 : les valves vues d'en haut
    s += g("2-7", image("valves.png", 0, 0, 420, 378) + d.texte(210, 468, "les valves vues d'en haut (oreillettes retirées) · en bas du dessin : l'avant (sternum)", "middle", GRIS, 10.5, False))
    s += noms_valves(d, "2-4")
    s += g("2", d.signal(A[0], A[1], A[2] + 6, SANG_FONCE) + d.signal(P[0], P[1], P[2] + 6, VEINE_FONCE))
    s += d.legende("2", "vues d'en haut : la valve pulmonaire est devant la valve aortique")
    s += g("3", f'<circle cx="{A[0]}" cy="{A[1]}" r="{A[2]}" fill="#6d4c41" opacity=".45"/>' + d.signal(A[0], A[1], A[2] + 6))
    s += d.legende("3", "la valve aortique est malade", ROUGE)
    s += g("4-5", trou(A[0], A[1], A[2] - 4))
    s += d.legende("4", "la valve aortique malade est retirée")
    s += g("5-6", trou(P[0], P[1], P[2] - 4))
    s += g("5-7", f'<g class="glisse" style="--dx:{P[0] - A[0]}px;--dy:{P[1] - A[1]}px">' + piece("valves.png", P, (A[0], A[1], A[2] + 2), "pp") + "</g>")
    s += d.noms("5-7", d.nom(70, 404, "valve pulmonaire du|patient (en position|aortique)", (A[0] - 10, A[1] + 30), "middle", VERT))
    s += d.legende("5", "la valve pulmonaire du patient passe en position aortique", VERT)
    s += g("6-7", piece("valves-protheses.png", PROTH_BIO, (P[0], P[1], P[2]), "ph"))
    s += d.noms("6-7", d.nom(350, 404, "homogreffe|(valve d'un donneur)", (P[0] + 20, P[1] + 30), "middle", "#1e4f8a"))
    s += d.legende("6", "une homogreffe remplace la valve pulmonaire")
    s += g("7", d.signal(A[0], A[1], A[2] + 6, VERT) + d.signal(P[0], P[1], P[2] + 6, VERT))
    s += d.legende("7", "les deux valves fonctionnent", VERT)
    return d.svg(s, "Intervention de Ross")


def endocardite():
    d = Dessin((-14, -14, 420 + 28, 378 + 120), 13)
    s = g("1", image("valves.png", 0, 0, 420, 378) + d.signal(276, 140, 66, VERT))
    s += d.noms("1", d.nom(330, 410, "valve mitrale saine", (300, 160), "middle"))
    s += d.legende("1", "une valve saine s'ouvre et se ferme à chaque battement")
    s += g("2", image("endocardite-zoom.png", 90, 0, 239, 239) + d.signal(210, 110, 70))
    s += d.noms("2", d.nom(210, 290, "végétations : amas de bactéries|et de caillots sur la valve", (190, 160), "middle", ROUGE))
    s += d.legende("2", "des bactéries se fixent sur la valve : l'endocardite", ROUGE)
    s += g("3", image("endocardite.png", 24, 0, 371, 346)
           + d.chevrons("M260 240 C250 200 250 160 262 120", ROUGE_FLUX, 3, 1.4))
    s += d.noms("3", d.nom(210, 380, "le sang reflue vers l'oreillette", (262, 150), "middle", ROUGE))
    s += d.legende("3", "la valve détruite ne ferme plus", ROUGE)
    # la planche des prothèses a aussi une bioprothèse en position pulmonaire : on y remet la valve pulmonaire normale
    P = VA["pulmonaire"]
    s += g("4-5", image("valves-protheses.png", 0, 0, 419, 378) + piece("valves.png", P, (P[0], P[1], P[2] + 1), "endo-p"))
    s += d.noms("4-5", d.nom(330, 410, "valve mitrale|remplacée (mécanique)", (300, 140), "middle", "#1e4f8a"))
    s += d.legende("4", "le chirurgien répare la valve ou la remplace")
    s += g("5", d.signal(278, 137, 64, VERT))
    s += d.legende("5", "la valve fonctionne de nouveau", VERT)
    return d.svg(s, "Chirurgie de l'endocardite")


# ================================================================== AORTE ABDOMINALE (aorte-*.png, 461 x 663)
def anevrisme():
    d = Dessin((-124, 330, 720, 432), 12, 20)
    E = Etiquettes(d, 5, 16, 456)
    s = ('<defs><clipPath id="an-corps"><rect x="26" y="330" width="420" height="392"/></clipPath></defs>'
         '<g clip-path="url(#an-corps)">' + image("aorte-normale.png", 0, 0, 461, 663)
         + g("2-5", image("aorte-anevrisme.png", 0, 0, 462, 663)) + "</g>")
    E.ajoute("1", "g", 370, "aorte|abdominale", (232, 400), SANG_FONCE).ajoute("1", "g", 450, "artère|mésentérique|supérieure", (232, 428))
    E.ajoute("1", "d", 446, "artère|rénale", (300, 446)).ajoute("1", "g", 610, "artère|iliaque", (196, 612))
    s += d.legende("1", "l'aorte abdominale et ses branches")
    s += g("2", d.signal(232, 490, 46))
    E.ajoute("2", "d", 478, "anévrisme|sous les|artères|rénales", (262, 478), ROUGE)
    s += d.legende("2", "une portion de l'aorte est dilatée : l'anévrisme", ROUGE)
    tube = (f'<rect x="206" y="456" width="52" height="86" rx="10" fill="#b3d4e8" stroke="{TRAIT}" stroke-width="2"/>'
            + "".join(f'<path d="M208 {y} Q232 {y + 5} 256 {y}" fill="none" stroke="#6a9cbc" stroke-width="2"/>' for y in range(464, 540, 7))
            + "".join(f'<line x1="{x}" y1="452" x2="{x}" y2="460" stroke="#263238" stroke-width="1.4"/>' for x in range(210, 256, 6))
            + "".join(f'<line x1="{x}" y1="538" x2="{x}" y2="546" stroke="#263238" stroke-width="1.4"/>' for x in range(210, 256, 6)))
    s += g("3", '<rect x="198" y="448" width="68" height="104" fill="#fdf0e8"/>' + tube)
    E.ajoute("3", "d", 480, "prothèse|(tube)", (258, 480), "#1e4f8a")
    s += d.legende("3", "1re solution : la portion dilatée est remplacée par un tube")
    # Axes mesurés sur la planche (centre de la lumière) : collet sous les artères rénales x 233, bifurcation y 558,
    # iliaque gauche du dessin 213 (y 564) -> 193 (600) -> 181 (636), iliaque droite 249 -> 269 -> 280.
    guide = "M285 660 L280 636 L269 600 L256 576 L247 558 C238 542 234 522 233 486 L233 446"
    s += g("4", chemin(guide, "#fff", 6, ' pathLength="1" class="trace"') + chemin(guide, "#455a64", 3, ' pathLength="1" class="trace"'))
    E.ajoute("4", "d", 600, "guide et|cathéter|depuis|l'aine", (276, 620))
    s += d.legende("4", "2e solution : une endoprothèse amenée par l'artère de l'aine")
    s += ('<defs><pattern id="maille" patternUnits="userSpaceOnUse" width="9" height="9">'
          '<rect width="9" height="9" fill="#dfe6ea"/><path d="M0 4.5 L4.5 0 L9 4.5 L4.5 9 Z" fill="none" stroke="#607d8b" stroke-width="1.1"/></pattern></defs>')
    corps = "M233 452 L233 534"
    jambe_g = "M228 530 C226 546 218 558 213 565 L193 600 L185 622"
    jambe_d = "M238 530 C240 546 245 556 249 565 L269 600 L277 622"
    def piece_endo(d_, l, delai):
        st = f' pathLength="1" class="trace" style="animation-delay:{delai}s;animation-duration:1.6s"'
        return (f'<path d="{d_}" fill="none" stroke="#37474f" stroke-width="{l + 3}" stroke-linecap="butt" stroke-linejoin="round"{st}/>'
                f'<path d="{d_}" fill="none" stroke="url(#maille)" stroke-width="{l}" stroke-linecap="butt" stroke-linejoin="round"{st}/>')
    # déploiement de haut en bas : le corps se plaque dans le collet, puis les deux jambages dans les iliaques
    s += g("5", piece_endo(corps, 27, 0.3) + piece_endo(jambe_g, 12, 1.6) + piece_endo(jambe_d, 12, 1.6)
           + f'<g class="pop" style="animation-delay:3.4s">'
           + d.chevrons("M233 400 L233 532 C230 548 220 558 213 565 L193 600 L184 626", ROUGE_FLUX, 2, 1.8)
           + d.chevrons("M233 400 L233 532 C236 548 245 556 249 565 L269 600 L278 626", ROUGE_FLUX, 2, 1.8) + "</g>")
    E.ajoute("5", "d", 470, "endopro-|thèse en Y", (244, 496), "#455a64").ajoute("5", "g", 500, "poche|exclue", (212, 492))
    s += d.legende("5", "le sang passe dans l'endoprothèse : la poche est exclue", VERT)
    return d.svg(s + E.rendu(), "Anévrisme de l'aorte")


# ================================================================== POUMONS (poumons-plevre.png, 1067 x 1218)
LOBES = {
    "lsd": "M100 640 C120 520 190 390 270 310 C320 268 390 250 420 280 C440 330 440 450 450 560 C460 650 480 720 495 755 C440 720 380 680 340 668 C260 660 160 650 100 645 Z",
    "lmd": "M100 645 C160 650 260 660 340 668 C380 680 440 720 495 755 C500 800 500 850 470 915 C400 950 340 990 300 1012 C270 960 220 900 180 860 C140 820 100 790 75 772 C80 720 90 680 100 645 Z",
    "lid": "M75 772 C100 790 140 820 180 860 C220 900 270 960 300 1012 C340 990 400 950 470 915 C440 990 400 1040 320 1075 C240 1110 160 1150 110 1162 C70 1160 50 1120 48 1040 C46 950 56 850 75 772 Z",
    "lsg": "M640 258 C700 240 790 300 860 400 C900 470 930 560 950 640 C975 720 995 780 997 822 C900 805 780 790 622 776 C600 720 560 650 548 580 C545 470 580 330 640 258 Z",
    "lig": "M622 776 C780 790 900 805 997 822 C1005 900 1010 1000 1005 1120 C990 1150 960 1150 930 1110 C880 1080 800 1072 700 1072 C650 1072 625 1040 620 990 C615 920 615 840 622 776 Z",
}
NOM_LOBES = {"lsd": ("lobe supérieur|droit", (310, 420)), "lmd": ("lobe moyen", (330, 790)), "lid": ("lobe inférieur|droit", (200, 1030)),
             "lsg": ("lobe supérieur|gauche", (780, 520)), "lig": ("lobe inférieur|gauche", (820, 960))}


def poumons_dessin():
    # colonnes de noms à gauche et à droite des poumons : aucun nom n'est posé sur l'anatomie
    return Dessin((-250, 120, 1087 + 490, 1218 - 120 + 130), 30, 42)


PAGE_POUMONS = '<rect x="-250" y="120" width="1577" height="1228" fill="#fff"/>'
LOBE_COTE = {"lsd": ("g", 420), "lmd": ("g", 760), "lid": ("g", 1030), "lsg": ("d", 520), "lig": ("d", 960)}


def etiquettes_poumons(d, nb):
    return Etiquettes(d, nb, -20, 1100)


def noms_poumons(E, e, sauf=(), trachee=True):
    if trachee:
        E.ajoute(e, "d", 170, "trachée", (520, 250))
    for k, (t, c) in NOM_LOBES.items():
        if k not in sauf:
            cote, y = LOBE_COTE[k]
            E.ajoute(e, cote, y, t.replace("|", " ").replace(" ", "|"), c, "#4a2340")
    return E


def retire(d, cle):
    return (f'<path d="{LOBES[cle]}" fill="#fbf3dc" stroke="#8d6e63" stroke-width="4" stroke-dasharray="14 10"/>')


def zone(cle, couleur="#6a1b9a", op=".45"):
    return f'<path d="{LOBES[cle]}" fill="{couleur}" opacity="{op}" class="signal"/>'


def agrafes(d):
    return "".join(f'<line x1="{x}" y1="{y - 9}" x2="{x}" y2="{y + 9}" stroke="#263238" stroke-width="4"/>' for x, y in d)


def lobectomie():
    d = poumons_dessin()
    E = etiquettes_poumons(d, 4)
    noms_poumons(E, "1-2")
    noms_poumons(E, "3-4", ("lid",))
    E.ajoute("3-4", "g", 1030, "lobe|inférieur|retiré", (200, 1030), "#5d4037")
    s = image("poumons-plevre.png", 0, 0, 1067, 1218)
    s += d.legende("1", "poumon droit : 3 lobes · poumon gauche : 2 lobes")
    s += g("2", zone("lid"))
    s += d.legende("2", "le lobe inférieur droit est atteint", ROUGE)
    s += g("3-4", retire(d, "lid") + agrafes([(430, 960), (446, 944)]))
    s += d.legende("3", "le lobe est retiré avec sa bronche")
    s += g("4", d.signal(300, 720, 150, VERT))
    s += d.legende("4", "les autres lobes continuent à respirer", VERT)
    return d.svg(s + E.rendu(), "Lobectomie")


def segmentectomie():
    d = poumons_dessin()
    E = etiquettes_poumons(d, 4)
    noms_poumons(E, "1-4")
    seg = "M104 628 C118 560 150 500 196 450 C232 500 250 570 246 652 C196 650 146 640 104 628 Z"
    s = image("poumons-plevre.png", 0, 0, 1067, 1218)
    s += g("1-4", chemin("M196 450 C232 500 250 570 246 652", "#5d4037", 4, ' stroke-dasharray="10 8"')
           + chemin("M246 560 C320 540 380 500 430 470", "#5d4037", 4, ' stroke-dasharray="10 8"'))
    s += d.legende("1", "chaque lobe est divisé en segments (pointillés)")
    s += g("2", f'<path d="{seg}" fill="#6a1b9a" opacity=".4" class="signal"/><circle cx="184" cy="574" r="22" fill="#4e342e"/>')
    E.ajoute("2", "g", 580, "lésion", (184, 574), ROUGE)
    s += d.legende("2", "la lésion est dans un seul segment", ROUGE)
    s += g("3-4", f'<path d="{seg}" fill="#fbf3dc" stroke="#8d6e63" stroke-width="4" stroke-dasharray="14 10"/>' + agrafes([(214, 480), (236, 540), (246, 610)]))
    E.ajoute("3-4", "g", 580, "segment|retiré", (170, 580), "#5d4037")
    s += d.legende("3", "seul ce segment est retiré")
    s += g("4", d.signal(280, 760, 170, VERT))
    s += d.legende("4", "le reste du lobe et du poumon est préservé", VERT)
    return d.svg(s + E.rendu(), "Segmentectomie")


def pneumectomie():
    d = poumons_dessin()
    E = etiquettes_poumons(d, 4)
    noms_poumons(E, "1")
    s = image("poumons-plevre.png", 0, 0, 1067, 1218)
    s += d.legende("1", "les deux poumons sont en place")
    s += g("2", PAGE_POUMONS + image("poumons-tumeur.png", 34, 150, 1000, 890))
    E.ajoute("2", "g", 450, "tumeur|étendue|(poumon|droit)", (300, 450), ROUGE)
    s += d.legende("2", "une tumeur étendue atteint un poumon", ROUGE)
    droit = LOBES["lsd"] + " " + LOBES["lmd"] + " " + LOBES["lid"]
    s += g("3-4", f'<path d="{droit}" fill="#fbf3dc" stroke="#fbf3dc" stroke-width="6"/>'
           + '<path d="M100 640 C120 520 190 390 270 310 C320 268 390 250 420 280 C440 330 440 450 450 560 C460 650 480 720 495 755 C500 800 500 850 470 915 C440 990 400 1040 320 1075 C240 1110 160 1150 110 1162 C70 1160 50 1120 48 1040 C46 950 56 850 75 772 C80 720 90 680 100 645 Z" fill="none" stroke="#8d6e63" stroke-width="4" stroke-dasharray="14 10"/>'
           + agrafes([(470, 600), (486, 612)]))
    E.ajoute("3-4", "g", 760, "poumon|droit|retiré", (200, 760), "#5d4037").ajoute("3-4", "d", 620, "poumon|gauche", (800, 620), "#4a2340")
    s += d.legende("3", "le poumon entier est retiré")
    s += g("4", d.signal(270, 760, 120, GRIS))
    s += d.legende("4", "le patient respire avec un seul poumon")
    return d.svg(s + E.rendu(), "Pneumectomie")


def wedge():
    d = poumons_dessin()
    E = etiquettes_poumons(d, 4)
    noms_poumons(E, "1-4")
    coin = "M92 532 L262 500 L118 700 Z"
    s = image("poumons-plevre.png", 0, 0, 1067, 1218)
    s += d.legende("1", "les deux poumons sont en place")
    s += g("2-3", '<circle cx="138" cy="580" r="20" fill="#4e342e"/>' + d.signal(138, 580, 40))
    E.ajoute("2", "g", 580, "lésion", (138, 580), ROUGE)
    s += d.legende("2", "petite lésion au bord du poumon", ROUGE)
    s += g("3", f'<path d="{coin}" fill="{ROUGE}" fill-opacity=".18" stroke="{ROUGE}" stroke-width="7" stroke-dasharray="16 10"/>')
    E.ajoute("3", "g", 580, "coin|découpé", (110, 600), ROUGE)
    s += d.legende("3", "une petite portion en forme de coin est découpée")
    s += g("4", f'<path d="{coin}" fill="#fbf3dc" stroke="#8d6e63" stroke-width="6" stroke-dasharray="16 10"/>'
           + agrafes([(190, 515), (226, 508), (214, 570), (188, 610), (160, 650), (134, 680)]))
    E.ajoute("4", "g", 580, "coin|retiré", (110, 600), "#5d4037")
    s += d.legende("4", "seul ce coin est retiré : le poumon est conservé", VERT)
    return d.svg(s + E.rendu(), "Résection en coin (wedge)")


def mediastinoscopie():
    d = poumons_dessin()
    E = etiquettes_poumons(d, 5)
    gg = [(452, 470), (560, 500), (448, 560), (566, 586), (505, 650)]
    gangl = "".join(f'<ellipse cx="{x}" cy="{y}" rx="24" ry="17" fill="#c5e1a5" stroke="#33691e" stroke-width="3"/>' for x, y in gg)
    s = image("poumons-plevre.png", 0, 0, 1067, 1218) + gangl
    E.ajoute("1-5", "g", 170, "trachée", (492, 250))
    E.ajoute("1-5", "d", 520, "ganglions", (588, 500), "#33691e")
    s += d.legende("1", "le médiastin est l'espace entre les deux poumons")
    s += g("2-5", chemin("M470 210 L540 210", "#b71c1c", 6))
    E.ajoute("2-5", "d", 200, "incision|à la base|du cou", (540, 210), ROUGE)
    s += d.legende("2", "petite incision à la base du cou")
    scope = "M505 140 L505 210 L512 300 L520 420 L524 480"
    s += g("3-4", chemin(scope, TRAIT, 16, ' pathLength="1" class="trace"') + chemin(scope, "#b0bec5", 12, ' pathLength="1" class="trace"'))
    E.ajoute("3-4", "g", 330, "médiasti-|noscope", (512, 330))
    s += d.legende("3", "un endoscope est glissé le long de la trachée")
    s += g("4", d.signal(560, 500, 40))
    s += d.legende("4", "un ou plusieurs ganglions sont prélevés")
    s += g("5", '<rect x="1092" y="820" width="226" height="170" rx="16" fill="#e3f2fd" stroke="#64b5f6" stroke-width="4"/>'
           + '<ellipse cx="1205" cy="870" rx="30" ry="20" fill="#c5e1a5" stroke="#33691e" stroke-width="3"/>'
           + d.texte(1205, 930, "au", "middle", "#1565c0", 36) + d.texte(1205, 968, "laboratoire", "middle", "#1565c0", 36))
    s += d.legende("5", "les ganglions prélevés sont analysés", VERT)
    return d.svg(s + E.rendu(), "Médiastinoscopie")


def talcage():
    d = poumons_dessin()
    E = etiquettes_poumons(d, 5)
    E.ajoute("1-5", "d", 170, "trachée", (520, 250))
    air = ("M98 590 C120 470 190 340 300 262 C200 300 120 420 70 560 C40 680 30 880 40 1100 C60 1120 70 1130 90 1140 "
           "C80 1000 80 800 98 590 Z")
    s = image("poumons-plevre.png", 0, 0, 1067, 1218)
    s += g("1", chemin("M98 560 C140 450 200 360 290 270", "#ad1457", 5) + chemin("M86 590 C70 700 60 880 66 1100", "#ad1457", 5)
           + chemin("M80 548 C122 436 184 342 276 252", "#ec407a", 5) + chemin("M68 588 C52 700 42 880 48 1100", "#ec407a", 5)
           + d.signal(84, 560, 34, "#ad1457"))
    E.ajoute("1", "g", 560, "plèvre|(deux|feuillets)", (50, 560), "#ad1457")
    s += d.legende("1", "le poumon est entouré par la plèvre (2 feuillets)")
    s += g("2-3", f'<path d="{air}" fill="#e1f5fe" stroke="#0277bd" stroke-width="4" opacity=".9"/>')
    E.ajoute("2-3", "g", 800, "air ou|liquide", (60, 800), "#0277bd")
    s += d.legende("2", "de l'air ou du liquide décolle les deux feuillets", ROUGE)
    talc = "".join(f'<circle cx="{x}" cy="{y}" r="7" fill="#fff" stroke="#9e9e9e" stroke-width="2"/>'
                   for x, y in ((70, 640), (64, 720), (60, 800), (58, 880), (60, 960), (66, 1040), (90, 520), (120, 450), (160, 390), (200, 340)))
    s += g("3-5", talc)
    E.ajoute("3", "g", 1000, "talc", (64, 1000))
    s += d.legende("3", "du talc est injecté entre les deux feuillets")
    s += g("4-5", chemin("M86 590 C70 700 60 880 66 1100", "#ad1457", 9) + chemin("M98 560 C140 450 200 360 290 270", "#ad1457", 9))
    E.ajoute("4-5", "g", 700, "feuillets|collés", (72, 700), "#ad1457")
    s += d.legende("4", "le talc fait coller les deux feuillets")
    s += g("5", d.signal(80, 800, 60, VERT))
    s += d.legende("5", "les feuillets restent collés : moins de récidives", VERT)
    return d.svg(s + E.rendu(), "Talcage ou pleurodèse")


# ================================================================== ARTÈRE EN COUPE LONGITUDINALE
# artere-plaque.png et artere-caillot.png : 744 x 292 (même cadrage) ; artere-saine.png : 743 x 271, alignée par le bas (+21).
AR_PLAQUE = "M200 58 C260 44 470 44 532 70 C516 102 470 126 400 136 C330 136 262 122 212 92 Z"
AR_CAILLOT = "M240 110 C270 84 330 80 400 84 C450 86 494 96 500 130 C506 170 470 230 430 244 C380 250 300 236 252 204 C236 180 232 140 240 110 Z"


def artere_dessin():
    return Dessin((-20, -86, 784, 520), 24)


def fogarty():
    d = artere_dessin()
    s = (f'<defs><clipPath id="fg-caillot"><path d="{AR_CAILLOT}"/></clipPath></defs>'
         + g("1-4", image("artere-caillot.png", 0, 0, 744, 292)) + g("5", image("artere-plaque.png", 0, 0, 744, 292)))
    s += d.noms("1", d.nom(330, -50, "caillot récent (thrombus)", (372, 168)), d.nom(10, 336, "le sang est arrêté ici", (240, 170)),
                d.nom(744, 336, "plus de sang en aval", (600, 170), "end", ROUGE))
    s += g("1", d.signal(372, 166, 120) + d.chevrons("M10 160 L210 160", ROUGE_FLUX, 2, 2.2, frein=True))
    s += d.legende("1", "un caillot récent bouche l'artère", ROUGE)
    sonde = "M-20 168 L580 168"
    s += g("2-3", chemin(sonde, "#fff", 9, ' pathLength="1" class="trace"') + chemin(sonde, "#455a64", 5, ' pathLength="1" class="trace"'))
    s += d.noms("2", d.nom(560, -50, "sonde de Fogarty|passée au-delà du caillot", (580, 168), "middle"))
    s += d.legende("2", "la sonde est passée dans l'artère, au-delà du caillot")
    ballon = '<ellipse cx="600" cy="168" rx="34" ry="52" fill="#cfe3f1" fill-opacity=".85" stroke="#37474f" stroke-width="3"/>'
    s += g("3", f'<g class="gonfle">{ballon}</g>')
    s += d.noms("3", d.nom(640, -40, "ballonnet|gonflé", (620, 130), "middle"))
    s += d.legende("3", "le ballonnet est gonflé après le caillot")
    sortie = (f'<g clip-path="url(#fg-caillot)">{image("artere-caillot.png", 0, 0, 744, 292)}</g>' + ballon
              + chemin("M-200 168 L566 168", "#455a64", 5))
    s += g("4", image("artere-plaque.png", 0, 0, 744, 292)
           + f'<g transform="translate(-330 0)"><g class="glisse" style="--dx:330px">{sortie}</g></g>')
    s += d.noms("4", d.nom(372, -50, "le ballonnet ramène le caillot", None, "middle"))
    s += d.legende("4", "la sonde est retirée doucement : le caillot sort avec elle")
    s += g("5", d.chevrons("M10 180 L730 180", ROUGE_FLUX, 4, 2.2))
    s += d.noms("5", d.nom(372, -50, "artère libérée", (372, 180), "middle", VERT))
    s += d.legende("5", "le sang circule de nouveau", VERT)
    return d.svg(s, "Embolectomie à la sonde de Fogarty", {"3": (300, -70, 460, 305)})


def flot_plaque(d, duree=3.6):
    """Sang qui remplit toute la lumière de l'artère (lumière mesurée : y 88 à 230) et se resserre sous la plaque
    (lumière restante : y 146 à 230 au milieu)."""
    s = ""
    for i, (y0, ym) in enumerate([(102, 156), (128, 170), (154, 184), (180, 198), (204, 211), (222, 223)]):
        s += d.chevrons(f"M10 {y0} L200 {y0} C262 {y0} 272 {ym} 332 {ym} L440 {ym} C500 {ym} 512 {y0} 572 {y0} L730 {y0}",
                        ROUGE_FLUX, 1, duree + (i % 3) * 0.25, 0.95)
    return s


def flot_sain(d, duree=2.2):
    return "".join(d.chevrons(f"M10 {y} L730 {y}", ROUGE_FLUX, 1, duree + (i % 3) * 0.2, 0.95)
                   for i, y in enumerate([100, 124, 148, 172, 196, 220]))


def endarteriectomie():
    """Texte : data/pocket/interventions.json (endarteriectomie). Chaque étape est un geste animé (CSS, js/animation.js
    relance les animations quand l'étape s'affiche) : clamps, incision au bistouri, décollement de la plaque à la spatule,
    suture point par point, retrait des clamps et reprise du flux."""
    d = artere_dessin()
    st = lambda **v: ' style="' + ";".join(f"{k.replace('_', '-')}:{x}" for k, x in v.items()) + '"'
    s = (f'<defs><clipPath id="ea-plaque"><path d="{AR_PLAQUE}"/></clipPath></defs>'
         + g("1-3", image("artere-plaque.png", 0, 0, 744, 292)) + g("4-6", image("artere-saine.png", 0, 21, 743, 271)))

    def clamp(x):
        return (f'<g transform="translate({x} 0)">'
                f'<path d="M-9 -78 L-9 -20 M9 -78 L9 -20" stroke="#455a64" stroke-width="5" stroke-linecap="round"/>'
                f'<circle cx="-14" cy="-86" r="10" fill="none" stroke="#455a64" stroke-width="5"/><circle cx="14" cy="-86" r="10" fill="none" stroke="#455a64" stroke-width="5"/>'
                f'<rect x="-9" y="-24" width="18" height="320" rx="9" fill="#b0bec5" stroke="#263238" stroke-width="3"/>'
                + "".join(f'<line x1="-6" y1="{y}" x2="6" y2="{y}" stroke="#607d8b" stroke-width="2"/>' for y in range(0, 290, 16))
                + '</g>')
    pinces = clamp(70) + clamp(675)
    # 1 : la plaque rétrécit l'artère, le sang passe mal
    s += d.noms("1", d.nom(366, -50, "plaque d'athérome", (366, 90), "middle"), d.nom(10, 336, "paroi de l'artère", (110, 270)),
                d.nom(744, 336, "passage rétréci", (420, 185), "end"))
    s += g("1", flot_plaque(d))
    s += d.legende("1", "une plaque rétrécit l'artère", ROUGE)
    # 2 : les clamps descendent de part et d'autre, puis le sang s'arrête
    s += g("2", f'<g class="efface"{st(animation_delay="2.4s")}>' + flot_plaque(d) + "</g>"
           + f'<g class="bouge"{st(__y0="-380px", animation_duration="1.8s", animation_delay=".3s")}>{pinces}</g>')
    s += g("3-5", pinces)
    s += d.noms("2", d.nom(372, -50, "clamps : le sang est arrêté", (675, -10), "middle"))
    s += d.legende("2", "l'artère est clampée de part et d'autre de la plaque")
    # 3 : le bistouri ouvre la paroi, puis l'ouverture s'écarte
    incision = "M190 40 C300 37 440 37 548 40"
    bistouri = ('<g transform="translate(190 40)"><g class="bouge"' + st(__x1="358px", animation_duration="3.2s", animation_delay=".3s") + '>'
                '<path d="M0 0 L-6 -30 L10 -34 Z" fill="#cfd8dc" stroke="#263238" stroke-width="2"/>'
                '<rect x="-4" y="-104" width="16" height="74" rx="5" fill="#546e7a" stroke="#263238" stroke-width="2" transform="rotate(8 4 -30)"/></g></g>')
    s += g("3", chemin(incision, "#263238", 3, ' pathLength="1" class="trace"')
           + chemin(incision, "#5d1010", 2, ' class="ouvre"' + st(__l0="0", __l1="14", animation_delay="3.6s"))
           + f'<g class="efface"{st(animation_delay="3.6s")}>{bistouri}</g>')
    s += d.noms("3", d.nom(366, -50, "incision de la paroi (bistouri)", (300, 38), "middle"))
    s += d.legende("3", "le chirurgien ouvre l'artère sur la plaque")
    # 4 : la spatule glisse entre la plaque et la paroi, puis la plaque est sortie
    s += g("4-5", chemin(incision, "#5d1010", 14))
    # la spatule passe par l'ouverture et glisse entre la plaque et la paroi (plan de clivage, bord supérieur de la plaque)
    spatule = ('<g transform="translate(232 62)"><g class="bouge"' + st(__x1="270px", animation_duration="1.8s", animation_delay=".3s") + '>'
               '<path d="M0 0 L-34 -58" stroke="#eceff1" stroke-width="9" stroke-linecap="round"/>'
               '<path d="M0 0 L-34 -58" stroke="#607d8b" stroke-width="3" stroke-linecap="round"/>'
               '<rect x="-46" y="-150" width="16" height="96" rx="6" fill="#78909c" stroke="#263238" stroke-width="2" transform="rotate(30 -38 -58)"/></g></g>')
    plaque = (f'<g clip-path="url(#ea-plaque)">{image("artere-plaque.png", 0, 0, 744, 292)}</g>')
    s += g("4", f'<g class="bouge"{st(__y1="-150px", animation_duration="2s", animation_delay="2.3s")}>{plaque}</g>'
           + f'<g class="efface"{st(animation_delay="2.2s")}>{spatule}</g>')
    s += d.noms("4", d.nom(645, -62, "plaque décollée|et retirée", (520, 20), "end"))
    s += d.noms("4", d.nom(96, -56, "spatule", (196, -40)))
    s += d.legende("4", "la plaque est décollée de la paroi, puis retirée")
    # 5 : surjet : le fil ferme l'ouverture point par point
    surjet = "M196 30 L214 50 L232 30 L250 50 L268 30 L286 50 L304 30 L322 50 L340 30 L358 50 L376 30 L394 50 L412 30 L430 50 L448 30 L466 50 L484 30 L502 50 L520 30 L538 50"
    # la paroi se referme derrière le fil, de gauche à droite, au rythme du surjet
    s += g("5", chemin(incision, "#5d1010", 14) + chemin(incision, "#fcb296", 16, ' pathLength="1" class="trace"')
           + chemin(incision, "#5d1010", 2.5, ' pathLength="1" class="trace"')
           + chemin(surjet, "#1a237e", 2.6, ' pathLength="1" class="trace"'))
    s += d.noms("5", d.nom(366, -50, "suture (fil)", (366, 40), "middle"))
    s += d.legende("5", "l'artère est refermée par une suture")
    # 6 : les clamps sont retirés, le sang repasse dans l'artère élargie
    s += g("6", chemin(incision, "#5d1010", 2.5) + chemin(surjet, "#1a237e", 2.6)
           + f'<g class="bouge"{st(__y1="-380px", animation_duration="1.6s", animation_delay=".3s")}><g class="efface"{st(animation_delay="1.3s")}>{pinces}</g></g>'
           + f'<g class="pop"{st(animation_delay="1.6s")}>' + flot_sain(d) + "</g>")
    s += d.noms("6", d.nom(366, -50, "clamps retirés : le sang repasse", (366, 178), "middle", VERT))
    s += d.legende("6", "le sang circule de nouveau dans l'artère élargie", VERT)
    return d.svg(s, "Endartériectomie", {"3,5": (150, -80, 440, 292)})


# ================================================================== ANGIOPLASTIE (artere-stenose 710 x 201, puis planches droites)
def angioplastie():
    """Comme une vidéo : la planche suivante apparaît pendant que le geste se fait (le ballonnet se gonfle, le stent
    s'ouvre), pour que l'on voie la transformation plutôt qu'une image qui en remplace une autre."""
    d = Dessin((-20, -80, 750, 420), 22)
    st = lambda **v: ' style="' + ";".join(f"{k.replace('_', '-')}:{x}" for k, x in v.items()) + '"'
    guide = "M-30 76 L200 76 C280 72 340 66 400 70 C470 78 540 110 600 125"
    zone = "M290 71 C330 67 360 66 400 70"
    s = g("1-3", image("artere-stenose.png", 0, 0, 710, 201))
    s += g("3", f'<g class="pop"{st(animation_delay="2s", animation_duration="1.4s")}>' + image("angioplastie-ballonnet.png", 0, 31, 710, 166) + "</g>")
    s += g("4", image("angioplastie-ballonnet.png", 0, 31, 710, 166)
           + f'<g class="pop"{st(animation_delay="2.6s", animation_duration="1.4s")}>' + image("angioplastie-stent.png", -36, 48, 748, 158) + "</g>")
    s += g("5", image("stent-en-place.png", 0, 48, 710, 167)
           + f'<g class="efface"{st(animation_delay=".6s", animation_duration="1.8s")}>' + image("angioplastie-stent.png", -36, 48, 748, 158) + "</g>")
    s += d.noms("1", d.nom(350, -46, "plaque d'athérome", (350, 40), "middle"), d.nom(0, 240, "artère", (100, 70)),
                d.nom(710, 240, "passage rétréci", (360, 70), "end"))
    s += g("1", d.chevrons("M0 76 L200 76 C280 72 340 66 400 70 C470 78 540 110 600 125 L705 132", ROUGE_FLUX, 3, 3.2))
    s += d.legende("1", "une plaque rétrécit l'artère", ROUGE)
    # 2 : le guide avance, puis le ballonnet dégonflé glisse sur le guide jusqu'au rétrécissement
    ballon_plie = chemin(zone, "#cfe3f1", 12) + chemin(zone, "#37474f", 1.5) + chemin("M-200 76 L200 76 C250 74 270 72 290 71", "#90a4ae", 6)
    s += g("2", chemin(guide, "#fff", 8, ' pathLength="1" class="trace"') + chemin(guide, "#455a64", 4, ' pathLength="1" class="trace"')
           + f'<g class="bouge"{st(__x0="-420px", animation_duration="2.6s", animation_delay="3.2s")}>{ballon_plie}</g>')
    s += d.noms("2", d.nom(345, -46, "ballonnet dégonflé", (345, 66), "middle"))
    s += d.legende("2", "un ballonnet dégonflé est amené jusqu'au rétrécissement")
    # 3 : le ballonnet se gonfle dans le rétrécissement ; la planche « ballonnet gonflé » apparaît pendant le gonflement
    s += g("3", f'<g class="efface"{st(animation_delay="2.6s")}>' + chemin(guide, "#455a64", 4) + '<ellipse cx="345" cy="72" rx="62" ry="26" class="gonfle" '
             f'fill="#cfe3f1" fill-opacity=".9" stroke="#37474f" stroke-width="2"{st(animation_duration="2.4s")}/></g>')
    s += d.noms("3", d.nom(366, -46, "ballonnet gonflé", (366, 98), "middle"), d.nom(710, 240, "plaque écrasée contre la paroi", (330, 60), "end"))
    s += d.legende("3", "le ballonnet gonflé dilate l'artère et écrase la plaque")
    # 4 : le stent serti sur un ballonnet avance sur le guide, puis s'ouvre contre la paroi
    maille = "".join(f'<path d="M{x} 115 L{x + 9} 133 M{x + 9} 115 L{x} 133" stroke="#9e9e9e" stroke-width="1.6"/>' for x in range(300, 420, 9))
    stent_serti = (chemin("M-200 124 L296 124", "#90a4ae", 6) + '<rect x="296" y="114" width="128" height="20" rx="6" fill="#cfe3f1" stroke="#37474f" stroke-width="1.5"/>' + maille)
    s += g("4", f'<g class="bouge"{st(__x0="-460px", animation_duration="2.4s", animation_delay=".3s")}>'
           f'<g class="efface"{st(animation_delay="2.8s")}>{stent_serti}</g></g>')
    s += d.noms("4", d.nom(390, -46, "stent sur le ballonnet", (390, 110), "middle"))
    s += d.legende("4", "si besoin, un stent est déployé par le ballonnet")
    # 5 : le ballonnet est dégonflé et retiré ; le stent reste ; le sang repasse
    s += g("5", f'<g class="pop"{st(animation_delay="2.2s")}>' + d.chevrons("M0 132 L705 132", ROUGE_FLUX, 4, 2.2) + "</g>")
    s += d.noms("5", d.nom(370, -46, "stent laissé en place", (370, 110), "middle", VERT))
    s += d.legende("5", "le stent maintient l'artère ouverte", VERT)
    return d.svg(s, "Angioplastie et stent", {"2": (130, -70, 440, 290)})


# ================================================================== JAMBE (arteres.png, 500 x 1303 : système artériel, silhouette)
JB = {"fc": (190, 640), "fs": (186, 830), "pop": (198, 950), "jambe": (197, 1090), "pied": (217, 1248)}
JB_TRONC_HAUT = "M230 558 C214 584 196 616 188 646 C182 672 181 700 181 730 L183 790 L186 830"
JB_TRONC_BAS = " L192 880 L197 920 L199 960 L204 1000 L201 1040 L197 1090 L199 1120 L203 1160 L215 1200 L217 1240"


def jambe_dessin():
    return Dessin((14, 548, 400, 820), 12)


def jambe_image(etapes="", clip="jb-clip"):
    return g(etapes, f'<g clip-path="url(#{clip})">{image("arteres.png", 0, 0, 500, 1303)}</g>')


def jambe_defs(extra=""):
    return f'<defs><clipPath id="jb-clip"><rect x="100" y="548" width="160" height="760"/></clipPath>{extra}</defs>'


def noms_jambe(d, e="", sauf=()):
    n = d.nom
    items = [("fc", n(272, 640, "artère fémorale|commune", JB["fc"])), ("fs", n(272, 800, "artère fémorale|superficielle", JB["fs"])),
             ("pop", n(272, 930, "artère poplitée|(derrière le genou)", JB["pop"])), ("jambe", n(272, 1100, "artères|de la jambe", JB["jambe"])),
             ("pied", n(272, 1262, "artères du pied", JB["pied"]))]
    return d.noms(e, *[x for k, x in items if k not in sauf])


def occlusion(dpath, x, y, d):
    return chemin(dpath, "#4e342e", 7) + chemin(dpath, "#8d6e63", 3, ' stroke-dasharray="4 4"') + d.signal(x, y, 34)


def pontage_jambe(titre, occ, occ_c, greffon, arret, apres, nom_greffon, legendes, sauf, zoom):
    d = jambe_dessin()
    s = jambe_defs() + jambe_image()
    s += noms_jambe(d, "1")
    s += g("1", d.chevrons(JB_TRONC_HAUT + JB_TRONC_BAS, ROUGE_FLUX, 4, 3))
    s += d.legende("1", legendes[0])
    s += g("2-4", occlusion(occ, occ_c[0], occ_c[1], d))
    s += g("2", d.chevrons(arret, ROUGE_FLUX, 2, 2.6, frein=True))
    s += d.noms("2", d.nom(272, occ_c[1], "artère bouchée|(plus de sang après)", occ_c, "start", ROUGE))
    s += d.legende("2", legendes[1], ROUGE)
    s += g("3-4", tube_servier(greffon, 4.5, "#6d8fd0", True, ' pathLength="1" class="trace"'))
    s += d.noms("3-4", d.nom(272, occ_c[1] - 70, nom_greffon, (218, occ_c[1] - 20), "start", "#2f4f9e"), noms_jambe(d, "", sauf))
    s += d.legende("3", legendes[2])
    s += g("4", d.chevrons(apres, ROUGE_FLUX, 4, 3))
    s += d.legende("4", legendes[3], VERT)
    return d.svg(s, titre, zoom)


def pontage_femoral():
    return pontage_jambe(
        "Pontage fémoral",
        "M184 800 L192 880", (188, 840),
        "M182 700 C206 730 218 800 216 870 C214 915 207 945 199 958",
        "M230 558 C214 584 196 616 188 646 C182 672 181 700 181 730 L183 790",
        "M230 558 C214 584 196 616 188 646 C182 680 182 696 182 700 C206 730 218 800 216 870 C214 915 207 945 199 958 L204 1000 L201 1040 L197 1090 L199 1120 L203 1160 L215 1200 L217 1240",
        "greffon : veine grande|saphène ou prothèse",
        ["artère fémorale commune → fémorale superficielle → poplitée", "l'artère fémorale superficielle est bouchée",
         "un greffon contourne la zone bouchée", "le sang passe par le greffon jusqu'à la jambe"],
        ("fs", "pied"), {"2": (100, 560, 330, 560), "3,4": (100, 600, 330, 560)})


def pontage_arteriel_mi():
    return pontage_jambe(
        "Pontage artériel du membre inférieur",
        "M197 920 L200 976", (198, 948),
        "M190 870 C212 890 220 950 216 1000 C214 1024 208 1036 203 1042",
        "M230 558 C214 584 196 616 188 646 C182 672 181 700 181 730 L183 790 L186 830 L192 880 L196 910",
        "M230 558 C214 584 196 616 188 646 C182 672 181 700 181 730 L183 790 L186 830 L190 870 C212 890 220 950 216 1000 C214 1024 208 1036 203 1042 L197 1090 L199 1120 L203 1160 L215 1200 L217 1240",
        "greffon|(dérivation)",
        ["le sang circule normalement dans l'artère", "l'artère poplitée est bouchée au genou",
         "un greffon relie l'artère saine avant et après", "le sang arrive de nouveau dans la jambe"],
        ("fc", "fs", "pied"), {"2": (100, 668, 330, 560), "3,4": (100, 760, 330, 560)})


def amputation():
    d = jambe_dessin()
    pied = ('<filter id="jb-necrose" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" '
            'values="0.36 0.1 0 0 0.06  0.22 0.12 0 0 0.03  0.18 0.08 0.04 0 0.03  0 0 0 1 0"/></filter>'
            '<clipPath id="jb-pied"><path d="M100 1236 L260 1226 L260 1310 L100 1310 Z"/></clipPath>'
            '<clipPath id="jb-moignon"><rect x="100" y="548" width="160" height="490"/></clipPath>')
    s = jambe_defs(pied) + jambe_image("1-3")
    s += noms_jambe(d, "1")
    s += g("1", d.chevrons(JB_TRONC_HAUT + JB_TRONC_BAS + " L217 1252", ROUGE_FLUX, 4, 3))
    s += d.legende("1", "le sang arrive jusqu'au pied par les artères de la jambe")
    s += g("2-3", f'<g clip-path="url(#jb-pied)" filter="url(#jb-necrose)" opacity=".82" class="apparait">{image("arteres.png", 0, 0, 500, 1303)}</g>'
           + occlusion("M197 920 L200 976", 198, 948, d))
    s += g("2", d.chevrons("M230 558 C214 584 196 616 188 646 C182 672 181 700 181 730 L183 790 L186 830 L192 880 L196 910", ROUGE_FLUX, 2, 2.6, frein=True))
    s += d.noms("2", d.nom(272, 930, "circulation bloquée,|non rétablissable", (198, 948)),
                d.nom(272, 1200, "tissus non viables|(gangrène)", (205, 1268)))
    s += d.legende("2", "sans sang, les tissus meurent : gangrène", ROUGE)
    s += g("3", chemin("M142 1040 L250 1040", "#fff", 7) + chemin("M142 1040 L250 1040", ROUGE, 3.5, ' stroke-dasharray="10 6" class="signal"'))
    s += d.noms("3", d.nom(272, 1036, "niveau de la coupe :|sous le genou", (240, 1040)))
    s += d.legende("3", "le niveau est choisi là où les tissus sont bien vascularisés")
    s += g("4", f'<g clip-path="url(#jb-moignon)">{image("arteres.png", 0, 0, 500, 1303)}</g>'
           + '<path d="M158 1036 C160 1082 236 1082 238 1036 Z" fill="#fdeee6" stroke="none"/><path d="M158 1036 C160 1082 236 1082 238 1036" fill="none" stroke="#3b3b3b" stroke-width="1.6"/>'
           + "".join(f'<line x1="{x}" y1="{y - 4}" x2="{x}" y2="{y + 4}" stroke="#263238" stroke-width="1.4"/>' for x, y in ((178, 1066), (192, 1070), (206, 1070), (220, 1066))))
    s += d.noms("4", d.nom(272, 1060, "moignon refermé|(peau et muscle)", (200, 1070)))
    s += d.legende("4", "la partie non viable est retirée", VERT)
    return d.svg(s, "Amputation", {"2-4": (100, 780, 330, 540)})


DESSINS = {
    "anatomie-coeur": anatomie_coeur, "pontage-coronarien": pontage_coronarien, "coronarographie": coronarographie,
    "remplacement-valve-aortique": remplacement_valve_aortique, "ross": ross, "bentall": bentall,
    "tirone-david": tirone_david, "endocardite": endocardite, "greffe-cardiaque": greffe_cardiaque,
    "heartmate": heartmate, "anevrisme-aorte": anevrisme,
    "lobectomie": lobectomie, "segmentectomie": segmentectomie, "pneumectomie": pneumectomie,
    "wedge": wedge, "mediastinoscopie": mediastinoscopie, "talcage": talcage,
    "fogarty": fogarty, "endarteriectomie": endarteriectomie, "angioplastie-stent": angioplastie,
    "pontage-femoral": pontage_femoral, "pontage-arteriel-mi": pontage_arteriel_mi, "amputation": amputation,
}

if __name__ == "__main__":
    os.makedirs(SORTIE, exist_ok=True)
    for cle, fonction in DESSINS.items():
        with open(os.path.join(SORTIE, cle + ".svg"), "w", encoding="utf-8") as f:
            f.write(fonction())
    print(len(DESSINS), "animations sur planches générées dans", SORTIE)
