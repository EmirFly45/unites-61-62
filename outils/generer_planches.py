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
  python outils/generer_animations.py   (anciens dessins, pour les fiches pas encore refaites)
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

    def __init__(self, vb, t):
        self.vb = vb          # (x, y, largeur, hauteur)
        self.t = t            # taille du texte des noms

    def texte(self, x, y, txt, ancre="middle", couleur="#263238", taille=None, gras=True):
        tl = taille or self.t
        return (f'<text x="{x}" y="{y}" text-anchor="{ancre}" style="font:{600 if gras else 400} {tl}px system-ui,Segoe UI,Arial,sans-serif;'
                f'fill:{couleur};paint-order:stroke;stroke:#fff;stroke-width:{tl * 0.32:.1f}px;stroke-linejoin:round">{txt}</text>')

    def nom(self, x, y, txt, cible=None, ancre="start", couleur="#263238"):
        """Nom (lignes séparées par |) relié à sa structure par un trait fin."""
        t = self.t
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
            s += self.texte(x, round(y + i * h, 1), l, ancre, couleur)
        return s

    def noms(self, etapes, *items):
        return g(etapes, "".join(items), ' class="noms"')

    def legende(self, etapes, txt, couleur="#263238"):
        """Phrase courte en bas du dessin."""
        x, y, l, h = self.vb
        return g(etapes, self.texte(x + l / 2, y + h - self.t * 1.9, txt, "middle", couleur, self.t * 1.05))

    def signal(self, x, y, r, couleur=ROUGE):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{couleur}" stroke-width="{self.t * 0.28:.1f}" class="signal"/>'

    def chevrons(self, d, couleur, n=3, dur=1.6, taille=1.0):
        """Flèches qui avancent le long du trajet du sang."""
        k = self.t / 8.5 * taille
        forme = f"M{-4.5 * k:.1f} {-5 * k:.1f} L{3 * k:.1f} 0 L{-4.5 * k:.1f} {5 * k:.1f}"
        s = ""
        for i in range(n):
            s += (f'<g><path d="{forme}" fill="none" stroke="#fff" stroke-width="{5 * k:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
                  f'<path d="{forme}" fill="none" stroke="{couleur}" stroke-width="{2.8 * k:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
                  f'<animateMotion dur="{dur}s" repeatCount="indefinite" rotate="auto" begin="-{i * dur / n:.2f}s" path="{d}"/></g>')
        return s

    def svg(self, contenu, titre):
        x, y, l, h = self.vb
        credit = self.texte(x + l - self.t * 0.4, y + h - self.t * 0.45, CREDIT, "end", "#78909c", self.t * 0.62, False)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {l} {h}" role="img" aria-label="{titre}">'
                f'<rect x="{x}" y="{y}" width="{l}" height="{h}" fill="#fff"/>{contenu}{credit}</svg>')


def tube_servier(d, l, couleur="#e8573f", reflet=True, extra=""):
    """Vaisseau ou greffon dessiné dans le style des planches : contour foncé, couleur, reflet."""
    s = chemin(d, TRAIT, l + 2.4, extra) + chemin(d, couleur, l, extra)
    if reflet:
        s += chemin(d, "#fff", max(0.8, l * 0.18), f' opacity=".55" transform="translate({-l * 0.18:.1f} {-l * 0.12:.1f})"' + extra)
    return s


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


def noms_coupe(d, e=""):
    n = d.nom
    return d.noms(e,
                  n(-6, 40, "veine cave|supérieure", CP_REP["vcs"], "end"),
                  n(-6, 120, "nœud sinusal", CP_REP["sa"], "end"),
                  n(-6, 160, "oreillette|droite", CP_REP["od"], "end", VEINE_FONCE),
                  n(-6, 214, "nœud auriculo-|ventriculaire", CP_REP["nav"], "end"),
                  n(-6, 268, "valve|tricuspide", CP_REP["tricuspide"], "end"),
                  n(-6, 330, "ventricule|droit", CP_REP["vd"], "end", VEINE_FONCE),
                  n(-6, 420, "veine cave|inférieure", CP_REP["vci"], "end"),
                  n(389, 20, "aorte", (232, 30)),
                  n(389, 72, "tronc|pulmonaire", CP_REP["ap"]),
                  n(389, 130, "veines|pulmonaires", CP_REP["vp"]),
                  n(389, 180, "oreillette|gauche", CP_REP["og"], "start", SANG_FONCE),
                  n(389, 232, "valve aortique", CP_REP["aortique"]),
                  n(389, 262, "valve mitrale", CP_REP["mitrale"]),
                  n(389, 302, "septum", CP_REP["septum"]),
                  n(389, 344, "ventricule|gauche", CP_REP["vg"], "start", SANG_FONCE),
                  n(389, 410, "pointe (apex)", CP_REP["apex"]))


def coupe_dessin():
    return Dessin((-130, -14, 383 + 262, 460 + 52), 13)


def anatomie_coeur():
    d = coupe_dessin(); F = CP_FLUX
    s = image("coeur-coupe.png", 0, 0, 383, 460) + noms_coupe(d)
    s += d.legende("1", "bleu : sang pauvre en oxygène · rouge : sang riche en oxygène")
    s += g("2", d.chevrons(F["vcs"], BLEU_FLUX) + d.chevrons(F["vci"], BLEU_FLUX) + d.signal(78, 262, 26, VEINE_FONCE))
    s += g("3", d.chevrons(F["odvd"], BLEU_FLUX) + d.signal(*CP_REP["tricuspide"], 18))
    s += g("4", d.chevrons(F["vdap"], BLEU_FLUX, 4, 2.2) + d.signal(*CP_REP["ap"], 22, VEINE_FONCE))
    s += d.legende("4", "vers les poumons", VEINE_FONCE)
    s += g("5", d.chevrons(F["vpog"], ROUGE_FLUX) + d.signal(*CP_REP["og"], 26, SANG_FONCE))
    s += d.legende("5", "retour des poumons", SANG_FONCE)
    s += g("6", d.chevrons(F["ogvg"], ROUGE_FLUX) + d.signal(*CP_REP["mitrale"], 18))
    s += d.legende("6", "la paroi du ventricule gauche est la plus épaisse", SANG_FONCE)
    s += g("7", d.chevrons(F["vgao"], ROUGE_FLUX, 5, 2.6) + d.signal(*CP_REP["aortique"], 16))
    s += d.legende("7", "aorte → tout le corps", SANG_FONCE)
    s += g("8", "".join(d.chevrons(F[k], BLEU_FLUX if k in ("vcs", "vci", "odvd", "vdap") else ROUGE_FLUX, 3, 2.2) for k in F))
    s += d.legende("8", "la circulation complète")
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
    s += noms_coupe(d, "1")
    s += g("1", d.chevrons("M300 380 C272 330 220 280 180 236 C152 196 146 150 150 100", ROUGE_FLUX, 2, 3.4) + d.signal(*CP_REP["vg"], 40, SANG_FONCE))
    s += d.legende("1", "le ventricule gauche est dilaté et pompe trop faiblement", SANG_FONCE)
    s += g("3-5", gref)
    s += g("2-5", pompe)
    s += g("3-5", d.chevrons("M300 400 L322 432", ROUGE_FLUX, 2, 1.0) + d.chevrons(greffon, ROUGE_FLUX, 5, 3)
           + d.chevrons("M170 120 C156 80 176 40 210 26 L252 22", ROUGE_FLUX, 2, 1.4))
    s += d.noms("2-5", d.nom(389, 300, "pompe|(HeartMate)", (346, 452)), d.nom(-6, 200, "aorte|ascendante", (152, 150), "end"),
                d.nom(-6, 300, "ventricule|gauche", CP_REP["vg"], "end", SANG_FONCE))
    s += d.noms("3-5", d.nom(389, 380, "tube de sortie|vers l'aorte", (432, 330)))
    s += g("4-5", chemin(cable, "#263238", 3.5, ' pathLength="1" class="trace"')
           + '<rect x="-104" y="452" width="64" height="32" rx="6" fill="#eceff1" stroke="#263238" stroke-width="2"/>'
           + '<rect x="-104" y="400" width="26" height="34" rx="4" fill="#ffcc80" stroke="#8d6e63" stroke-width="1.6"/>'
           + '<rect x="-70" y="400" width="26" height="34" rx="4" fill="#ffcc80" stroke="#8d6e63" stroke-width="1.6"/>')
    s += d.noms("4-5", d.nom(-72, 388, "batteries", None, "middle"), d.nom(-72, 500, "contrôleur", None, "middle"),
                d.nom(389, 494, "câble à travers la peau", (200, 494)))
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


def noms_face(d, e="", coronaires=True):
    n = d.nom
    items = [n(-6, 40, "veine cave|supérieure", CF_REP["vcs"], "end"),
             n(-6, 110, "aorte|ascendante", CF_REP["aorte"], "end", SANG_FONCE),
             n(-6, 196, "oreillette|droite", CF_REP["od"], "end", VEINE_FONCE),
             n(-6, 470, "veine cave|inférieure", CF_REP["vci"], "end"),
             n(395, 60, "tronc|pulmonaire", CF_REP["ap"]),
             n(395, 160, "auricule|gauche", CF_REP["aur_g"]),
             n(395, 470, "ventricule|gauche", (360, 430), "start", SANG_FONCE)]
    if coronaires:
        items += [n(-6, 280, "artère coronaire|droite", CF_REP["cd"], "end"),
                  n(-6, 400, "ventricule|droit", CF_REP["vd"], "end", VEINE_FONCE),
                  n(395, 216, "tronc commun|(derrière l'artère|pulmonaire)", CF_REP["tc"]),
                  n(395, 270, "circonflexe", CF_REP["cx"]),
                  n(395, 316, "interventriculaire|antérieure (IVA)", CF_REP["ivi"]),
                  n(395, 380, "diagonale", CF_REP["diag"])]
    return d.noms(e, *items)


def face_dessin(bas=56):
    return Dessin((-122, -12, 389 + 250, 510 + bas), 13)


def flux_coronaires(d, ivi=True):
    s = d.chevrons(CF["cd"], ROUGE_FLUX, 3, 2.2, .8) + d.chevrons(CF["cx"], ROUGE_FLUX, 2, 1.8, .8)
    if ivi:
        s += d.chevrons(CF["ivi"], ROUGE_FLUX, 4, 2.6, .8) + d.chevrons(CF["diag"], ROUGE_FLUX, 2, 1.6, .8)
    return s


TERR_IVA = "M240 262 C262 276 296 300 326 330 C356 362 384 404 386 452 C376 480 346 496 318 500 C300 470 296 430 290 392 C280 350 262 310 244 286 Z"


def pontage_coronarien():
    d = face_dessin()
    s = image("coeur-face.png", 0, 0, 389, 510) + noms_face(d)
    s += g("1", flux_coronaires(d))
    s += d.legende("1", "coronaire droite, tronc commun → IVA et circonflexe")
    s += g("2-4", f'<path d="{TERR_IVA}" fill="#6d6d6d" opacity=".38" class="signal"/>')
    plaque = (f'<ellipse cx="{PLAQUE[0]}" cy="{PLAQUE[1]}" rx="6" ry="9" transform="rotate(-38 {PLAQUE[0]} {PLAQUE[1]})" '
              f'fill="#f7d774" stroke="#8a6d00" stroke-width="1.6"/>')
    s += g("2-5", plaque + d.chevrons("M237 253 C248 264 260 278 274 294", ROUGE_FLUX, 2, 1.2, .8)
           + d.chevrons(CF["cd"], ROUGE_FLUX, 3, 2.2, .8) + d.chevrons(CF["cx"], ROUGE_FLUX, 2, 1.8, .8))
    s += d.noms("2-5", d.nom(395, 350, "plaque", (PLAQUE[0] + 4, PLAQUE[1] + 6), "start", ROUGE))
    s += d.legende("2", "le territoire de l'IVA manque d'oxygène (ischémie)", ROUGE)
    # greffons possibles
    s += g("3", '<rect x="150" y="380" width="150" height="112" rx="8" fill="#fff" stroke="#b0bec5" stroke-width="1.5"/>'
           + tube_servier("M164 404 Q225 392 286 404", 6) + d.texte(225, 426, "artère thoracique interne", "middle", "#bf360c", 11)
           + tube_servier("M164 452 Q225 440 286 452", 6, "#7fa7d6") + d.texte(225, 476, "veine saphène", "middle", "#1e4f8a", 11))
    s += d.legende("3", "greffons possibles : artère thoracique interne, artère radiale, veine saphène")
    # artère thoracique interne gauche (née de l'artère sous-clavière gauche) jusqu'à l'IVA après la plaque
    pont = "M226 24 C262 30 330 52 360 120 C384 182 372 250 346 296 C334 316 322 330 306 344"
    s += g("4-5", tube_servier(pont, 6.5, "#e8573f", False, ' pathLength="1" class="trace"')
           + '<circle cx="306" cy="344" r="6.5" fill="none" stroke="#263238" stroke-width="1.6" stroke-dasharray="2 2"/>')
    s += d.noms("4-5", d.nom(395, 110, "artère thoracique|interne gauche", (372, 150)))
    s += d.legende("4", "anastomose : le greffon est cousu sur l'IVA après la plaque")
    s += g("5", f'<path d="{TERR_IVA}" fill="#ffe082" opacity=".28"/>'
           + d.chevrons(pont, ROUGE_FLUX, 5, 3, .8) + d.chevrons("M306 344 C318 360 324 372 324 380 C328 410 318 450 310 493", ROUGE_FLUX, 3, 1.8, .8)
           + d.chevrons(CF["diag"], ROUGE_FLUX, 2, 1.6, .8))
    s += d.legende("5", "le sang contourne la plaque : la paroi antérieure est de nouveau irriguée", VERT)
    return d.svg(s, "Pontage aorto-coronarien")


def coronarographie():
    d = face_dessin()
    s = image("coeur-face.png", 0, 0, 389, 510)
    s += g("1,3-5", noms_face(d))
    s += g("1", flux_coronaires(d))
    # étape 2 : la voie par l'aine sur le corps entier
    s += g("2", '<rect x="-122" y="-12" width="639" height="566" fill="#fff"/>' + image("catheterisme.png", 20, -10, 346, 528))
    s += d.legende("2", "cathéter par l'artère du poignet ou de l'aine, jusqu'à l'aorte")
    cath = "M300 -12 C276 6 236 4 200 6 C160 10 132 40 130 96 C128 150 134 200 150 232 C158 240 170 244 186 244"
    s += g("3-5", chemin(cath, "#fff", 7, ' pathLength="1" class="trace"') + chemin(cath, "#455a64", 3.6, ' pathLength="1" class="trace"'))
    s += d.noms("3-5", d.nom(395, 10, "cathéter", (240, 4)))
    s += g("3", d.signal(186, 244, 12))
    s += d.legende("3", "le bout du cathéter est à l'entrée de la coronaire gauche")
    opac = "".join(chemin(CF[k], "#fffde7", w, ' pathLength="1" class="trace" opacity=".95"') for k, w in (("ivi", 5), ("cx", 5), ("diag", 3.6), ("diag2", 3)))
    s += g("4-5", chemin("M186 244 L237 253", "#fffde7", 5, ' stroke-dasharray="3 3"') + opac)
    s += d.legende("4", "le produit de contraste dessine les artères à la radiographie", "#8a6d00")
    s += g("5", f'<ellipse cx="{PLAQUE[0]}" cy="{PLAQUE[1]}" rx="13" ry="11" fill="none" stroke="{ROUGE}" stroke-width="3" class="signal"/>'
           + chemin("M276 296 L288 312", "#8d6e63", 3.2))
    s += d.noms("5", d.nom(395, 350, "rétrécissement", (PLAQUE[0] + 8, PLAQUE[1] + 8), "start", ROUGE))
    s += d.legende("5", "un rétrécissement apparaît comme une zone plus étroite", ROUGE)
    return d.svg(s, "Coronarographie")


# --- racine de l'aorte, vue de face
RACINE_CLIP = '<clipPath id="{id}"><ellipse cx="145" cy="214" rx="40" ry="46"/></clipPath>'
TUBE_D = "M143 92 L143 236"


def tube_prothese(d, etapes, valve=False):
    """Tube prothétique (tissu annelé) posé sur l'aorte ascendante."""
    anneaux = "".join(f'<path d="M115 {y} Q143 {y + 6} 171 {y}" fill="none" stroke="#6a9cbc" stroke-width="2.2"/>' for y in range(104, 238, 9))
    s = (f'<rect x="113" y="92" width="60" height="150" rx="12" fill="#b3d4e8" stroke="{TRAIT}" stroke-width="2.2"/>{anneaux}'
         f'<rect x="120" y="98" width="8" height="136" rx="4" fill="#fff" opacity=".45"/>'
         + "".join(f'<line x1="{x}" y1="88" x2="{x}" y2="97" stroke="#263238" stroke-width="1.5"/>' for x in range(117, 172, 7)))
    if valve:
        s += '<ellipse cx="143" cy="240" rx="30" ry="7" fill="#90a4ae" stroke="#263238" stroke-width="2"/>'
    return g(etapes, s)


def racine_aorte(titre, bentall=True):
    d = face_dessin()
    s = image("coeur-face.png", 0, 0, 389, 510)
    s += noms_face(d, "", coronaires=False)
    s += d.noms("1", d.nom(-6, 280, "artère coronaire|droite", (150, 250), "end"),
                d.nom(395, 216, "tronc commun", CF_REP["tc"]),
                d.nom(-6, 236, "racine|de l'aorte", (140, 222), "end", SANG_FONCE))
    dilat = ('<defs>' + RACINE_CLIP.format(id="cr-" + titre[:3]) + '</defs>'
             f'<g clip-path="url(#cr-{titre[:3]})"><g transform="translate(145 214) scale(1.28) translate(-145 -214)">'
             + image("coeur-face.png", 0, 0, 389, 510) + "</g></g>")
    if bentall:
        s += g("2", dilat + d.signal(145, 214, 52))
        s += d.legende("2", "la racine de l'aorte et la valve aortique sont malades", ROUGE)
        s += g("3", '<ellipse cx="145" cy="212" rx="34" ry="40" fill="#fbe9e7" stroke="#8d6e63" stroke-width="2" stroke-dasharray="6 5"/>'
               + '<circle cx="150" cy="252" r="7" fill="#e8573f" stroke="#263238" stroke-width="1.6"/>'
               + '<circle cx="186" cy="244" r="7" fill="#e8573f" stroke="#263238" stroke-width="1.6"/>')
        s += d.noms("3", d.nom(-6, 236, "racine et valve|retirées", (128, 212), "end", "#5d4037"),
                    d.nom(395, 236, "coronaires détachées|(« boutons »)", (190, 244)))
        s += d.legende("3", "la valve et la racine sont retirées, les coronaires détachées")
        s += tube_prothese(d, "4-6", valve=True)
        s += d.noms("4-6", d.nom(-6, 160, "tube|avec valve", (116, 170), "end", "#1e4f8a"))
        s += d.legende("4", "un tube prothétique qui contient une valve est mis en place")
        s += g("5-6", '<circle cx="152" cy="232" r="7" fill="#e8573f" stroke="#263238" stroke-width="1.6"/><circle cx="152" cy="232" r="10" fill="none" stroke="#263238" stroke-dasharray="2 2"/>'
               + '<circle cx="172" cy="226" r="7" fill="#e8573f" stroke="#263238" stroke-width="1.6"/><circle cx="172" cy="226" r="10" fill="none" stroke="#263238" stroke-dasharray="2 2"/>')
        s += d.noms("5", d.nom(395, 236, "coronaires|réimplantées", (178, 228)))
        s += d.legende("5", "les coronaires sont refixées sur le tube")
        s += g("6", d.chevrons("M143 250 L143 100", ROUGE_FLUX, 3, 1.6) + flux_coronaires(d))
        s += d.legende("6", "le sang passe par la valve, le tube et les coronaires", VERT)
    else:
        s += g("1", dilat + d.signal(145, 214, 52))
        s += d.legende("1", "racine dilatée : la valve du patient peut être gardée", ROUGE)
        s += g("2", '<ellipse cx="145" cy="212" rx="34" ry="40" fill="#fbe9e7" stroke="#8d6e63" stroke-width="2" stroke-dasharray="6 5"/>'
               + '<path d="M120 236 Q132 222 143 236 Q154 222 166 236" fill="#fff8e1" stroke="#8d6e63" stroke-width="2"/>')
        s += d.noms("2", d.nom(-6, 236, "valve du patient|conservée", (143, 232), "end", VERT))
        s += d.legende("2", "la paroi malade est retirée, la valve est gardée")
        s += tube_prothese(d, "3-5")
        s += d.noms("3-5", d.nom(-6, 160, "tube|prothétique", (116, 170), "end", "#1e4f8a"))
        s += d.legende("3", "un tube prothétique est placé autour de la valve")
        s += g("4-5", '<path d="M120 236 Q132 222 143 236 Q154 222 166 236" fill="#fff8e1" stroke="#8d6e63" stroke-width="2"/>'
               + chemin("M116 240 L170 240", "#263238", 2, ' stroke-dasharray="3 3"'))
        s += d.noms("4", d.nom(-6, 280, "valve refixée|dans le tube", (143, 236), "end", VERT))
        s += d.legende("4", "la valve du patient est fixée à l'intérieur du tube")
        s += g("5", d.chevrons("M143 250 L143 100", ROUGE_FLUX, 3, 1.6) + flux_coronaires(d))
        s += d.legende("5", "la valve du patient fonctionne dans sa nouvelle racine", VERT)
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
             + image("coeur-face.png", 98, 128, 194, 254) + d.texte(195, 410, "cœur du donneur, conservé au froid", "middle", "#1565c0", 13))
    s += g("2", boite)
    s += d.legende("2", "le cœur du donneur est prélevé et transporté au froid")
    # étape 3 : on ne garde que les gros vaisseaux et l'arrière des oreillettes
    s += ('<defs><clipPath id="vx"><rect x="0" y="0" width="389" height="162"/>'
          '<rect x="40" y="440" width="90" height="70"/></clipPath></defs>')
    s += g("3", f'<g clip-path="url(#vx)">{coeur}</g>'
           + '<path d="M40 190 C60 160 120 150 200 152 C280 154 340 170 372 230 C392 300 388 420 330 496 C240 510 140 480 110 450 C60 420 40 300 40 190 Z" '
             'fill="none" stroke="#bcaaa4" stroke-width="2.5" stroke-dasharray="7 6"/>')
    s += d.noms("3", d.nom(-6, 110, "aorte", (140, 120), "end"), d.nom(395, 60, "artère|pulmonaire", (230, 120)),
                d.nom(-6, 40, "veine cave|supérieure", (78, 70), "end"), d.nom(-6, 470, "veine cave|inférieure", (80, 480), "end"))
    s += d.legende("3", "le cœur malade est retiré")
    s += g("4-5", f'<g class="glisse" style="--dx:180px;--dy:40px">{coeur}</g>')
    sutures = [(85, 172), (140, 150), (210, 150), (85, 442)]
    s += g("4", "".join(f'<line x1="{x - 18}" y1="{y}" x2="{x + 18}" y2="{y}" stroke="#212121" stroke-width="3" stroke-dasharray="3 3"/>' for x, y in sutures)
           + d.signal(85, 172, 12) + d.signal(140, 150, 12) + d.signal(210, 150, 12) + d.signal(85, 442, 12))
    s += d.legende("4", "sutures : veines caves, oreillette gauche, aorte, artère pulmonaire")
    s += g("5", noms_face(d) + flux_coronaires(d))
    s += d.legende("5", "le nouveau cœur bat", VERT)
    d.vb = (-122, -12, 389 + 250, 510 + 56)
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
    s += g("3", trou(A[0], A[1], A[2] - 4) + d.signal(A[0], A[1], A[2] + 8))
    s += d.legende("3", "les sigmoïdes malades et le calcaire sont retirés")
    s += g("4-5", piece("valves-protheses.png", PROTH_MECA, (A[0], A[1], A[2]), "pm"))
    s += g("4", '<rect x="150" y="2" width="130" height="80" rx="8" fill="#fff" stroke="#b0bec5"/>'
           + piece("valves-protheses.png", PROTH_MECA, (185, 38, 26), "pm2") + piece("valves-protheses.png", PROTH_BIO, (245, 38, 26), "pb2")
           + d.texte(185, 76, "mécanique", "middle", "#37474f", 9.5) + d.texte(245, 76, "biologique", "middle", "#37474f", 9.5))
    s += d.legende("4", "nouvelle valve : mécanique ou biologique")
    s += g("5", d.signal(A[0], A[1], A[2] + 6, VERT))
    s += d.legende("5", "la nouvelle valve s'ouvre et se ferme", VERT)
    return d.svg(s, "Remplacement de la valve aortique")


def ross():
    d = valves_dessin(); A = VA["aortique"]; P = VA["pulmonaire"]
    s = image("valves.png", 0, 0, 420, 378) + noms_valves(d)
    s += d.texte(210, 468, "les valves vues d'en haut (oreillettes retirées)", "middle", GRIS, 11, False)
    s += g("1", d.signal(A[0], A[1], A[2] + 6, SANG_FONCE) + d.signal(P[0], P[1], P[2] + 6, VEINE_FONCE))
    s += d.legende("1", "valve aortique (haut) et valve pulmonaire (bas)")
    s += g("2", f'<circle cx="{A[0]}" cy="{A[1]}" r="{A[2]}" fill="#6d4c41" opacity=".45"/>' + d.signal(A[0], A[1], A[2] + 6))
    s += d.legende("2", "la valve aortique est malade", ROUGE)
    s += g("3-4", trou(A[0], A[1], A[2] - 4))
    s += d.legende("3", "la valve aortique malade est retirée")
    s += g("4-5", trou(P[0], P[1], P[2] - 4))
    s += g("4-6", f'<g class="glisse" style="--dx:{P[0] - A[0]}px;--dy:{P[1] - A[1]}px">' + piece("valves.png", P, (A[0], A[1], A[2] + 2), "pp") + "</g>")
    s += d.noms("4-6", d.nom(400, 220, "valve pulmonaire|du patient", (A[0] + 30, A[1] - 10), "end", VERT))
    s += d.legende("4", "la valve pulmonaire du patient passe en position aortique", VERT)
    s += g("5-6", piece("valves-protheses.png", PROTH_BIO, (P[0], P[1], P[2]), "ph"))
    s += d.noms("5-6", d.nom(400, 350, "homogreffe|(valve d'un donneur)", (P[0] + 36, P[1] + 10), "end", "#1e4f8a"))
    s += d.legende("5", "une homogreffe remplace la valve pulmonaire")
    s += g("6", d.signal(A[0], A[1], A[2] + 6, VERT) + d.signal(P[0], P[1], P[2] + 6, VERT))
    s += d.legende("6", "les deux valves fonctionnent", VERT)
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
    s += g("4-5", image("valves-protheses.png", 0, 0, 419, 378))
    s += d.noms("4-5", d.nom(330, 410, "valve mitrale|remplacée (mécanique)", (300, 140), "middle", "#1e4f8a"))
    s += d.legende("4", "le chirurgien répare la valve ou la remplace")
    s += g("5", d.signal(278, 137, 64, VERT))
    s += d.legende("5", "la valve fonctionne de nouveau", VERT)
    return d.svg(s, "Chirurgie de l'endocardite")


# ================================================================== AORTE ABDOMINALE (aorte-*.png, 461 x 663)
def anevrisme():
    d = Dessin((26, 330, 420, 392), 12)
    s = image("aorte-normale.png", 0, 0, 461, 663)
    s += g("2-5", image("aorte-anevrisme.png", 0, 0, 462, 663))
    s += d.noms("1", d.nom(440, 352, "aorte|abdominale", (232, 400), "end"),
                d.nom(40, 400, "artère mésentérique|supérieure", (232, 428)),
                d.nom(440, 412, "artère rénale", (300, 446), "end"),
                d.nom(40, 600, "artère|iliaque", (196, 612)))
    s += d.legende("1", "l'aorte abdominale et ses branches")
    s += g("2", d.signal(232, 490, 46))
    s += d.noms("2", d.nom(440, 352, "anévrisme|sous les artères|rénales", (262, 478), "end"))
    s += d.legende("2", "une portion de l'aorte est dilatée : l'anévrisme", ROUGE)
    tube = (f'<rect x="206" y="456" width="52" height="86" rx="10" fill="#b3d4e8" stroke="{TRAIT}" stroke-width="2"/>'
            + "".join(f'<path d="M208 {y} Q232 {y + 5} 256 {y}" fill="none" stroke="#6a9cbc" stroke-width="2"/>' for y in range(464, 540, 7))
            + "".join(f'<line x1="{x}" y1="452" x2="{x}" y2="460" stroke="#263238" stroke-width="1.4"/>' for x in range(210, 256, 6))
            + "".join(f'<line x1="{x}" y1="538" x2="{x}" y2="546" stroke="#263238" stroke-width="1.4"/>' for x in range(210, 256, 6)))
    s += g("3", '<rect x="198" y="448" width="68" height="104" fill="#fdf0e8"/>' + tube)
    s += d.noms("3", d.nom(440, 352, "prothèse|(tube)", (258, 480), "end"))
    s += d.legende("3", "1re solution : la portion dilatée est remplacée par un tube")
    guide = "M300 670 C290 640 282 610 264 580 C250 556 240 530 236 480 L234 440"
    s += g("4-5", chemin(guide, "#fff", 6, ' pathLength="1" class="trace"') + chemin(guide, "#455a64", 3, ' pathLength="1" class="trace"'))
    s += d.noms("4", d.nom(440, 560, "guide et cathéter|depuis l'aine", (288, 640), "end"))
    s += d.legende("4", "2e solution : une endoprothèse amenée par l'artère de l'aine")
    endo = "M220 444 L244 444 L246 540 L262 600 L252 604 L236 552 L228 552 L212 604 L202 600 L218 540 Z"
    s += ('<defs><pattern id="maille" patternUnits="userSpaceOnUse" width="14" height="14">'
          '<rect width="14" height="14" fill="#cfd8dc"/><path d="M0 7 L7 0 L14 7 L7 14 Z" fill="none" stroke="#607d8b" stroke-width="1.6"/></pattern></defs>')
    s += g("5", f'<path d="{endo}" fill="url(#maille)" stroke="#37474f" stroke-width="1.8" opacity=".95"/>'
           + d.chevrons("M232 400 L232 540", ROUGE_FLUX, 3, 1.6))
    s += d.noms("5", d.nom(440, 352, "endoprothèse|en Y", (246, 500), "end"), d.nom(40, 470, "poche exclue", (212, 492)))
    s += d.legende("5", "le sang passe dans l'endoprothèse : la poche est exclue", VERT)
    return d.svg(s, "Anévrisme de l'aorte")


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
    return Dessin((-10, 120, 1087, 1218 - 120 + 130), 30)


def noms_poumons(d, e="", sauf=()):
    items = [d.nom(505, 160, "trachée", (505, 300), "middle")]
    for k, (t, c) in NOM_LOBES.items():
        if k not in sauf:
            items.append(d.texte(c[0], c[1], t.split("|")[0], "middle", "#4a2340"))
            if "|" in t:
                items.append(d.texte(c[0], c[1] + 34, t.split("|")[1], "middle", "#4a2340"))
    return d.noms(e, *items)


def retire(d, cle):
    return (f'<path d="{LOBES[cle]}" fill="#fbf3dc" stroke="#8d6e63" stroke-width="4" stroke-dasharray="14 10"/>')


def zone(cle, couleur="#6a1b9a", op=".45"):
    return f'<path d="{LOBES[cle]}" fill="{couleur}" opacity="{op}" class="signal"/>'


def agrafes(d):
    return "".join(f'<line x1="{x}" y1="{y - 9}" x2="{x}" y2="{y + 9}" stroke="#263238" stroke-width="4"/>' for x, y in d)


def lobectomie():
    d = poumons_dessin()
    s = image("poumons-plevre.png", 0, 0, 1067, 1218) + noms_poumons(d, "1-2") + noms_poumons(d, "3-4", ("lid",))
    s += d.legende("1", "poumon droit : 3 lobes · poumon gauche : 2 lobes")
    s += g("2", zone("lid"))
    s += d.legende("2", "le lobe inférieur droit est atteint", ROUGE)
    s += g("3-4", retire(d, "lid") + agrafes([(430, 960), (446, 944)]))
    s += d.legende("3", "le lobe est retiré avec sa bronche")
    s += g("4", d.signal(300, 720, 150, VERT))
    s += d.legende("4", "les autres lobes continuent à respirer", VERT)
    return d.svg(s, "Lobectomie")


def segmentectomie():
    d = poumons_dessin()
    seg = "M104 628 C118 560 150 500 196 450 C232 500 250 570 246 652 C196 650 146 640 104 628 Z"
    s = image("poumons-plevre.png", 0, 0, 1067, 1218) + noms_poumons(d)
    s += g("1-4", chemin("M196 450 C232 500 250 570 246 652", "#5d4037", 4, ' stroke-dasharray="10 8"')
           + chemin("M246 560 C320 540 380 500 430 470", "#5d4037", 4, ' stroke-dasharray="10 8"'))
    s += d.legende("1", "chaque lobe est divisé en segments (pointillés)")
    s += g("2", f'<path d="{seg}" fill="#6a1b9a" opacity=".4" class="signal"/><circle cx="184" cy="574" r="22" fill="#4e342e"/>')
    s += d.legende("2", "la lésion est dans un seul segment", ROUGE)
    s += g("3-4", f'<path d="{seg}" fill="#fbf3dc" stroke="#8d6e63" stroke-width="4" stroke-dasharray="14 10"/>' + agrafes([(214, 480), (236, 540), (246, 610)]))
    s += d.legende("3", "seul ce segment est retiré")
    s += g("4", d.signal(280, 760, 170, VERT))
    s += d.legende("4", "le reste du lobe et du poumon est préservé", VERT)
    return d.svg(s, "Segmentectomie")


def pneumectomie():
    d = poumons_dessin()
    s = image("poumons-plevre.png", 0, 0, 1067, 1218) + noms_poumons(d, "1")
    s += d.legende("1", "les deux poumons sont en place")
    s += g("2", '<rect x="-10" y="120" width="1087" height="1228" fill="#fff"/>' + image("poumons-tumeur.png", 34, 150, 1000, 890))
    s += d.noms("2", d.nom(540, 1120, "tumeur étendue (poumon droit)", (380, 450), "middle", ROUGE))
    s += d.legende("2", "une tumeur étendue atteint un poumon", ROUGE)
    droit = LOBES["lsd"] + " " + LOBES["lmd"] + " " + LOBES["lid"]
    s += g("3-4", f'<path d="{droit}" fill="#fbf3dc" stroke="#fbf3dc" stroke-width="6"/>'
           + '<path d="M100 640 C120 520 190 390 270 310 C320 268 390 250 420 280 C440 330 440 450 450 560 C460 650 480 720 495 755 C500 800 500 850 470 915 C440 990 400 1040 320 1075 C240 1110 160 1150 110 1162 C70 1160 50 1120 48 1040 C46 950 56 850 75 772 C80 720 90 680 100 645 Z" fill="none" stroke="#8d6e63" stroke-width="4" stroke-dasharray="14 10"/>'
           + agrafes([(470, 600), (486, 612)]))
    s += d.noms("3-4", d.nom(270, 760, "poumon droit|retiré", None, "middle", "#5d4037"), *[x for x in [d.texte(780, 520, "poumon gauche", "middle", "#4a2340")]])
    s += d.legende("3", "le poumon entier est retiré")
    s += g("4", d.signal(270, 760, 120, GRIS))
    s += d.legende("4", "le patient respire avec un seul poumon")
    return d.svg(s, "Pneumectomie")


def wedge():
    d = poumons_dessin()
    coin = "M90 560 L230 520 L130 660 Z"
    s = image("poumons-plevre.png", 0, 0, 1067, 1218) + noms_poumons(d)
    s += d.legende("1", "les deux poumons sont en place")
    s += g("2-3", '<circle cx="138" cy="580" r="20" fill="#4e342e"/>' + d.signal(138, 580, 40))
    s += d.legende("2", "petite lésion au bord du poumon", ROUGE)
    s += g("3", f'<path d="{coin}" fill="none" stroke="{ROUGE}" stroke-width="5" stroke-dasharray="14 10"/>')
    s += d.legende("3", "une petite portion en forme de coin est découpée")
    s += g("4", f'<path d="{coin}" fill="#fbf3dc" stroke="#8d6e63" stroke-width="4" stroke-dasharray="14 10"/>'
           + agrafes([(170, 543), (196, 534), (176, 600), (152, 630)]))
    s += d.legende("4", "seul ce coin est retiré : le poumon est conservé", VERT)
    return d.svg(s, "Résection en coin (wedge)")


def mediastinoscopie():
    d = poumons_dessin()
    gg = [(452, 470), (560, 500), (448, 560), (566, 586), (505, 650)]
    gangl = "".join(f'<ellipse cx="{x}" cy="{y}" rx="24" ry="17" fill="#c5e1a5" stroke="#33691e" stroke-width="3"/>' for x, y in gg)
    s = image("poumons-plevre.png", 0, 0, 1067, 1218) + gangl + d.noms("", d.nom(505, 160, "trachée", (505, 300), "middle"))
    s += d.noms("", d.nom(700, 470, "ganglions", (575, 498)))
    s += d.legende("1", "le médiastin est l'espace entre les deux poumons")
    s += g("2-5", chemin("M470 210 L540 210", "#b71c1c", 6))
    s += d.noms("2-5", d.nom(700, 210, "incision à la base du cou", (540, 210)))
    s += d.legende("2", "petite incision à la base du cou")
    scope = "M505 140 L505 210 L512 300 L520 420 L524 480"
    s += g("3-4", chemin(scope, TRAIT, 16, ' pathLength="1" class="trace"') + chemin(scope, "#b0bec5", 12, ' pathLength="1" class="trace"'))
    s += d.noms("3-4", d.nom(260, 300, "médiastinoscope", (508, 300), "middle"))
    s += d.legende("3", "un endoscope est glissé le long de la trachée")
    s += g("4", d.signal(560, 500, 40))
    s += d.legende("4", "un ou plusieurs ganglions sont prélevés")
    s += g("5", '<rect x="760" y="560" width="200" height="140" rx="16" fill="#e3f2fd" stroke="#64b5f6" stroke-width="4"/>'
           + '<ellipse cx="860" cy="630" rx="30" ry="20" fill="#c5e1a5" stroke="#33691e" stroke-width="3"/>'
           + d.texte(860, 680, "au laboratoire", "middle", "#1565c0"))
    s += d.legende("5", "les ganglions prélevés sont analysés", VERT)
    return d.svg(s, "Médiastinoscopie")


def talcage():
    d = poumons_dessin()
    air = ("M98 590 C120 470 190 340 300 262 C200 300 120 420 70 560 C40 680 30 880 40 1100 C60 1120 70 1130 90 1140 "
           "C80 1000 80 800 98 590 Z")
    s = image("poumons-plevre.png", 0, 0, 1067, 1218) + d.noms("", d.nom(505, 160, "trachée", (505, 300), "middle"))
    s += d.noms("1", d.nom(-4, 470, "plèvre|(2 feuillets)", (100, 520), "start", "#ad1457"))
    s += g("1", d.signal(96, 560, 30, "#ad1457"))
    s += d.legende("1", "le poumon est entouré par la plèvre (2 feuillets)")
    s += g("2-3", f'<path d="{air}" fill="#e1f5fe" stroke="#0277bd" stroke-width="4" opacity=".9"/>')
    s += d.noms("2-3", d.nom(-4, 1180, "air ou liquide", (60, 900), "start", "#0277bd"))
    s += d.legende("2", "de l'air ou du liquide décolle les deux feuillets", ROUGE)
    talc = "".join(f'<circle cx="{x}" cy="{y}" r="7" fill="#fff" stroke="#9e9e9e" stroke-width="2"/>'
                   for x, y in ((70, 640), (64, 720), (60, 800), (58, 880), (60, 960), (66, 1040), (90, 520), (120, 450), (160, 390), (200, 340)))
    s += g("3-5", talc)
    s += d.noms("3", d.nom(300, 1180, "talc", (62, 880), "start"))
    s += d.legende("3", "du talc est injecté entre les deux feuillets")
    s += g("4-5", chemin("M86 590 C70 700 60 880 66 1100", "#ad1457", 9) + chemin("M98 560 C140 450 200 360 290 270", "#ad1457", 9))
    s += d.legende("4", "le talc fait coller les deux feuillets")
    s += g("5", d.signal(80, 800, 60, VERT))
    s += d.legende("5", "les feuillets restent collés : moins de récidives", VERT)
    return d.svg(s, "Talcage ou pleurodèse")


DESSINS = {
    "anatomie-coeur": anatomie_coeur, "pontage-coronarien": pontage_coronarien, "coronarographie": coronarographie,
    "remplacement-valve-aortique": remplacement_valve_aortique, "ross": ross, "bentall": bentall,
    "tirone-david": tirone_david, "endocardite": endocardite, "greffe-cardiaque": greffe_cardiaque,
    "heartmate": heartmate, "anevrisme-aorte": anevrisme,
    "lobectomie": lobectomie, "segmentectomie": segmentectomie, "pneumectomie": pneumectomie,
    "wedge": wedge, "mediastinoscopie": mediastinoscopie, "talcage": talcage,
}

if __name__ == "__main__":
    os.makedirs(SORTIE, exist_ok=True)
    for cle, fonction in DESSINS.items():
        with open(os.path.join(SORTIE, cle + ".svg"), "w", encoding="utf-8") as f:
            f.write(fonction())
    print(len(DESSINS), "animations sur planches générées dans", SORTIE)
