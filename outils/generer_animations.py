"""Génère les dessins animés des opérations (data/pocket/animations/<id>.svg).

Les dessins suivent l'anatomie réelle, vue de face (le côté droit du patient est à gauche de l'écran) :
- cœur : 4 cavités (OD, VD, OG, VG), 4 valves, veines caves, aorte, artère pulmonaire, veines pulmonaires,
  artères coronaires (coronaire droite, tronc commun, IVA, circonflexe) ;
- aorte abdominale : artères rénales, reins, bifurcation iliaque ;
- membre inférieur droit : artères iliaque externe, fémorale commune, fémorale profonde, fémorale superficielle,
  poplitée, tibiales antérieure et postérieure, fibulaire ; veine grande saphène ;
- thorax : trachée, carène, bronches souches et lobaires, poumon droit à 3 lobes (scissures horizontale et oblique),
  poumon gauche à 2 lobes (scissure oblique, incisure cardiaque), plèvres, côtes, diaphragme.
Référence anatomique : paramed-cardiologie.fr, « Anatomie du cœur » (consulté le 22/12/2026), et anatomie classique.
Les dessins restent simplifiés et ne sont pas à l'échelle.

Règles techniques :
- un élément visible seulement à certaines étapes est dans un <g data-e="1-3"> (ou "2,4") ;
- les classes d'animation (flux, bat, cuspe-g, trace, gonfle, glisse, pulse, signal) sont dans css/animations.css ;
- le texte des étapes est dans data/pocket/interventions.json (même numérotation).

Usage : python outils/generer_animations.py   (depuis la racine du projet)
"""
import json
import os

SORTIE = os.path.join("data", "pocket", "animations")

SANG = "#c62828"; SANG_CLAIR = "#f7c9c2"; PAROI = "#a52a2a"
VEINE = "#3f6fd1"; VEINE_CLAIR = "#c9d6f5"; VEINE_FONCE = "#1e3f91"; SANG_FONCE = "#7f1010"
GREFFON = "#2e86de"; PROTH = "#78909c"; PROTH_CLAIR = "#cfd8dc"
PLAQUE = "#e1b12c"; PLAQUE_TRAIT = "#9c7a12"
MUSCLE = "#d98b7e"; MUSCLE_TRAIT = "#8e4a40"; MUSCLE_PALE = "#d6b8b1"
ISCH = "#7d7d7d"; LESION = "#6a1b9a"; METAL = "#455a64"; CAILLOT = "#5d1414"
PEAU = "#f3d6c3"; PEAU_TRAIT = "#b98d72"; NECROSE = "#3e2723"
POUMON = "#f4bcb5"; POUMON_TRAIT = "#b86d66"; BRONCHE = "#9fb3c8"; BRONCHE_TRAIT = "#5f7a96"
VALVE = "#fbf3e4"; VALVE_TRAIT = "#8d6e63"; ROUGE = "#d32f2f"; VERT = "#2e7d32"


# ------------------------------------------------------------------ outils
def g(etapes, contenu, extra=""):
    """Groupe visible seulement aux étapes indiquées ("" = toujours)."""
    e = f' data-e="{etapes}"' if etapes else ""
    return f"<g{e}{extra}>{contenu}</g>"


def chemin(d, couleur, largeur, extra=""):
    return (f'<path d="{d}" fill="none" stroke="{couleur}" stroke-width="{largeur}" '
            f'stroke-linecap="round" stroke-linejoin="round"{extra}/>')


def tube(d, paroi, lumiere, largeur):
    """Vaisseau vu en coupe : paroi foncée et lumière claire."""
    return chemin(d, paroi, largeur) + chemin(d, lumiere, largeur - 5)


def flux(d, couleur="#fff", extra=""):
    style = "" if couleur == "#fff" else f' style="stroke:{couleur}"'
    return f'<path d="{d}" class="flux{extra}"{style}/>'


def texte(x, y, t, ancre="middle", taille=11, couleur="#263238", gras=True):
    poids = "600" if gras else "400"
    return (f'<text x="{x}" y="{y}" text-anchor="{ancre}" style="font:{poids} {taille}px system-ui,Segoe UI,Arial,sans-serif;'
            f'fill:{couleur};paint-order:stroke;stroke:#fff;stroke-width:3px;stroke-linejoin:round">{t}</text>')


def cercle_signal(x, y, r, couleur=ROUGE):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{couleur}" stroke-width="2.5" class="signal"/>'


def nom(x, y, t, cible=None, ancre="start", taille=8.5, couleur="#37474f"):
    """Nom anatomique (lignes séparées par |), relié à sa structure par un trait fin."""
    lignes = t.split("|")
    h = taille * 1.2
    larg = max(len(l) for l in lignes) * taille * 0.55
    x0 = x if ancre == "start" else x - larg if ancre == "end" else x - larg / 2
    y0, y1 = y - taille * 0.8, y + (len(lignes) - 1) * h + taille * 0.25
    s = ""
    if cible:
        cx, cy = cible
        px = x0 - 2 if cx < x0 else x0 + larg + 2 if cx > x0 + larg else cx
        if x0 <= cx <= x0 + larg:
            py = y0 - 2 if cy < y0 else y1 + 2
        else:
            py = min(max(cy, y0 + 2), y1 - 2)
        s += (f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{cx}" y2="{cy}" stroke="#78909c" stroke-width=".8"/>'
              f'<circle cx="{cx}" cy="{cy}" r="1.6" fill="#546e7a"/>')
    for i, l in enumerate(lignes):
        s += texte(x, round(y + i * h, 1), l, ancre, taille, couleur)
    return s


def noms(etapes, *items):
    """Calque des noms anatomiques (bouton « Masquer les noms » dans l'application)."""
    return g(etapes, "".join(items), ' class="noms"')


def svg(contenu, titre, vb="0 0 400 300"):
    l, h = vb.split()[2:]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="{titre}">'
            f'<rect width="{l}" height="{h}" fill="#fff"/>{contenu}</svg>')


# ================================================================== CŒUR
# Un seul cœur dans toute l'application : la géométrie vient de js/coeur-geo.js,
# le même fichier que le module « Cycle cardiaque et rythmes ».
def _charger_coeur():
    txt = open(os.path.join("js", "coeur-geo.js"), encoding="utf-8").read()
    return json.loads(txt[txt.index("{"):txt.rindex("}") + 1])


COEUR = _charger_coeur()
CC = COEUR["couleurs"]; GEO = COEUR["geo"]
CADRE = (26, 26, 0.76)  # repère du cœur -> dessin 400 x 300 des opérations


def conv(x, y, cadre=CADRE):
    tx, ty, e = cadre
    return (round(tx + e * x, 1), round(ty + e * y, 1))


def dans_cadre(contenu, cadre=CADRE):
    tx, ty, e = cadre
    return f'<g transform="translate({tx} {ty}) scale({e})">{contenu}</g>'


def _pt(a, b, f):
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)


def _valve(v, ouv):
    """Deux feuillets (et leurs cordages pour les valves auriculo-ventriculaires), comme dans js/rythmes.js."""
    s = ""
    for h, o in ((v["h1"], v["ouv1"]), (v["h2"], v["ouv2"])):
        t = _pt(v["ferme"], o, ouv)
        m = _pt(h, t, 0.5)
        d = f"M{h[0]} {h[1]} Q{m[0]:.1f} {m[1] + 3:.1f} {t[0]:.1f} {t[1]:.1f}"
        s += chemin(d, CC["valveTrait"], 5) + chemin(d, CC["valve"], 2.6)
    if v.get("av"):
        mou = 7 * ouv
        for h, o, p in ((v["h1"], v["ouv1"], v["pil1"]), (v["h2"], v["ouv2"], v["pil2"])):
            t = _pt(v["ferme"], o, ouv)
            s += (f'<path d="M{t[0]:.1f} {t[1]:.1f} Q{(t[0] + p[0]) / 2 + mou:.1f} {(t[1] + p[1]) / 2:.1f} {p[0]} {p[1]}" '
                  f'fill="none" stroke="{CC["cordage"]}" stroke-width="{1.1 if ouv else 1.9}"/>')
    return s


def _tube(nom_geo, paroi, lumiere, largeur):
    return tube(GEO[nom_geo], paroi, lumiere, largeur)


def chevrons(d, couleur, n=3, dur=1.4):
    """Flèches qui avancent le long du trajet du sang (comme dans le module Cycle cardiaque)."""
    s = ""
    for i in range(n):
        s += (f'<g class="fleche"><path d="M-4.5 -5 L3 0 L-4.5 5" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
              f'<path d="M-4.5 -5 L3 0 L-4.5 5" fill="none" stroke="{couleur}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>'
              f'<animateMotion dur="{dur}s" repeatCount="indefinite" rotate="auto" begin="-{i * dur / n:.2f}s" path="{d}"/></g>')
    return s


BLEU, ROUGE_FLUX = CC["fluxBleu"], CC["fluxRouge"]


def fleches_cycle():
    """Flux synchronisés avec le battement : entrée en diastole, éjection en systole."""
    entree = "".join(chevrons(f["d"], CC[f["couleur"]]) for f in COEUR["flux"] if f["sens"] == "in")
    sortie = "".join(chevrons(f["d"], CC[f["couleur"]]) for f in COEUR["flux"] if f["sens"] == "out")
    return f'<g class="cy-dia">{entree}</g><g class="cy-sys">{sortie}</g>'


def coeur_section(pale=False, cycle=True, dilate=False, lent=False, conduction=True, fleches=False):
    """Cœur en coupe frontale (4 cavités, valves, cordages, piliers, gros vaisseaux), dans le repère du cœur."""
    muscle = MUSCLE_PALE if pale else CC["muscle"]
    V = COEUR["valves"]
    s = (_tube("aorteDesc", CC["paroi"], CC["sangClair"], 24) + _tube("vci", CC["veine"], CC["veineClair"], 26)
         + _tube("apDroite", CC["veine"], CC["veineClair"], 15) + _tube("apGauche", CC["veine"], CC["veineClair"], 15)
         + _tube("vp1", CC["paroi"], CC["sangClair"], 13) + _tube("vp2", CC["paroi"], CC["sangClair"], 13))
    v = (f'<path d="{GEO["vOut"]}" fill="{muscle}" stroke="{CC["muscleTrait"]}" stroke-width="2"/>'
         f'<path d="{GEO["vd"]}" fill="{CC["veineClair"]}" stroke="{CC["veine"]}" stroke-width="1.4"/>'
         f'<path d="{GEO["vg"]}" fill="{CC["sangClair"]}" stroke="{CC["paroi"]}" stroke-width="1.4"/>')
    v += "".join(f'<ellipse cx="{x}" cy="{y}" rx="6" ry="9" fill="{CC["pilier"]}"/>' for x, y in COEUR["piliers"])
    av_ouvertes = _valve(V["tricuspide"], 1) + _valve(V["mitrale"], 1)
    av_fermees = _valve(V["tricuspide"], 0) + _valve(V["mitrale"], 0)
    v += (f'<g class="cy-dia">{av_ouvertes}</g><g class="cy-sys">{av_fermees}</g>' if cycle else av_ouvertes)
    v = f'<g class="cy-vent">{v}</g>' if cycle else v
    if dilate:
        v = f'<g transform="translate(214 178) scale(1.08) translate(-214 -178)">{v}</g>'
    s += v
    for k in ("od", "og"):
        coul = CC["veineClair"] if k == "od" else CC["sangClair"]
        o = f'<path d="{GEO[k]}" fill="{coul}" stroke="{muscle}" stroke-width="4.5"/>'
        s += f'<g class="cy-oreil">{o}</g>' if cycle else o
    s += (_tube("vcs", CC["veine"], CC["veineClair"], 26) + _tube("tbc", CC["paroi"], CC["sangClair"], 13)
          + _tube("carotide", CC["paroi"], CC["sangClair"], 10) + _tube("sousClav", CC["paroi"], CC["sangClair"], 11)
          + _tube("aorte", CC["paroi"], CC["sangClair"], 26) + _tube("troncAP", CC["veine"], CC["veineClair"], 24))
    sig_fermees = _valve(V["aortique"], 0) + _valve(V["pulmonaire"], 0)
    sig_ouvertes = _valve(V["aortique"], 1) + _valve(V["pulmonaire"], 1)
    s += (f'<g class="cy-dia">{sig_fermees}</g><g class="cy-sys">{sig_ouvertes}</g>' if cycle else sig_fermees)
    if conduction:
        s += "".join(chemin(GEO[k], CC["conduction"], 2.2, ' opacity=".35"') for k in ("voieInter", "bachmann", "his", "brDroite", "brGauche"))
        s += "".join(f'<ellipse cx="{x}" cy="{y}" rx="6" ry="4.5" fill="{CC["conduction"]}" stroke="#8d6e00" stroke-width="1" opacity=".7"/>'
                     for x, y in COEUR["noeuds"].values())
    if fleches:
        s += fleches_cycle()
    return f'<g class="cy{" cy-lent" if lent else ""}">{s}</g>'


# ---------- vue de face : même cœur, vu de l'extérieur, avec les artères coronaires dans les sillons
CD = "M206 170 C190 178 160 184 132 184 C112 186 104 198 104 216 C106 236 116 252 132 266"
CD_POST = "M132 266 C150 282 172 292 196 300"
CONUS = "M206 172 C204 182 200 190 196 198"
MARG_D = "M106 214 C128 232 158 252 196 270"
TC = "M220 168 L234 176"
IVA = "M234 176 C232 196 230 216 232 236 C236 262 248 290 268 314"
IVA_POINTE = "M268 314 C276 322 288 320 294 312"
CX = "M234 176 C256 170 284 168 306 170 C322 176 332 188 338 204"
CX_POST = "M338 204 C340 220 338 236 334 250"
MARGINALE = "M330 190 C334 216 330 246 318 274"
DIAG = "M232 204 C252 214 274 230 288 252"
DIAG2 = "M233 240 C250 252 264 268 272 290"
SEPTALES = "M232 214 L224 220 M231 230 L223 235 M234 252 L227 257"
FLUX_GAUCHE = "M220 168 L234 176 " + IVA[IVA.index("C"):]
TERR_IVA = "M234 176 C220 200 212 240 214 280 C230 300 256 316 286 318 C300 300 300 270 292 246 C280 216 262 192 244 178 Z"
TERR_CX = "M306 170 C324 178 338 196 340 224 C342 256 330 290 304 312 C302 276 296 240 284 212 C278 196 284 178 306 170 Z"
TERR_CD = "M206 170 C176 184 128 184 108 196 C100 220 108 248 132 270 C160 292 190 304 220 306 C212 270 212 228 222 196 C216 184 210 176 206 170 Z"
FLUX_AORTE = "M214 160 C212 140 208 124 206 100 C204 56 236 34 272 36 C306 38 326 52 332 76 L334 220"


def coronaires_face(couleur=SANG, larg=1.0):
    c = chemin(CD, couleur, 4.6 * larg) + chemin(CONUS, couleur, 1.8 * larg) + chemin(MARG_D, couleur, 2.4 * larg)
    c += chemin(CD_POST, couleur, 3.4 * larg, ' stroke-dasharray="5 4" opacity=".7"')
    c += chemin(TC, couleur, 5.6 * larg) + chemin(IVA, couleur, 4.4 * larg) + chemin(IVA_POINTE, couleur, 2.8 * larg, ' stroke-dasharray="4 3" opacity=".7"')
    c += chemin(DIAG, couleur, 2.8 * larg) + chemin(DIAG2, couleur, 2.2 * larg) + chemin(SEPTALES, couleur, 1.4 * larg, ' opacity=".8"')
    c += chemin(CX, couleur, 4 * larg) + chemin(MARGINALE, couleur, 2.6 * larg) + chemin(CX_POST, couleur, 3 * larg, ' stroke-dasharray="5 4" opacity=".7"')
    return c


def coeur_face(pale=False, lent=False, coronaires=True, cycle=True):
    """Le même cœur vu de face : le ventricule droit forme la face antérieure, le VG le bord gauche."""
    muscle = MUSCLE_PALE if pale else "#e39b8d"
    sombre = "#c7a69e" if pale else "#cf7d70"
    s = (_tube("aorteDesc", CC["paroi"], CC["sangClair"], 24) + _tube("vci", CC["veine"], CC["veineClair"], 26)
         + _tube("apDroite", CC["veine"], CC["veineClair"], 15) + _tube("apGauche", CC["veine"], CC["veineClair"], 15)
         + _tube("vp1", CC["paroi"], CC["sangClair"], 13) + _tube("vp2", CC["paroi"], CC["sangClair"], 13))
    v = f'<path d="{GEO["vOut"]}" fill="{muscle}" stroke="{CC["muscleTrait"]}" stroke-width="2"/>'
    v += (f'<path d="M120 186 L206 176 C222 196 228 230 232 262 C240 290 254 308 268 316 C230 318 190 304 160 286 '
          f'C128 266 108 240 104 212 Z" fill="{"#d9bfb8" if pale else "#eaa99c"}"/>')
    for d, l in ((CD, 9), (IVA, 9), (CX, 9), (MARG_D, 5)):
        v += chemin(d, "#f6e3b0", l, ' opacity=".85"')
    if coronaires:
        v += coronaires_face()
    s += f'<g class="cy-vent">{v}</g>' if cycle else v
    for k in ("od", "og"):
        o = f'<path d="{GEO[k]}" fill="{"#cdb2ab" if pale else "#d98d80"}" stroke="{CC["muscleTrait"]}" stroke-width="1.5"/>'
        s += f'<g class="cy-oreil">{o}</g>' if cycle else o
    s += f'<path d="M160 112 C176 98 198 104 200 120 C198 134 182 140 166 132 Z" fill="{sombre}" stroke="{CC["muscleTrait"]}" stroke-width="1.2"/>'
    s += f'<path d="M262 150 C264 134 284 126 300 134 C310 144 304 160 290 164 C276 166 266 160 262 150 Z" fill="{sombre}" stroke="{CC["muscleTrait"]}" stroke-width="1.2"/>'
    s += (_tube("vcs", CC["veine"], CC["veineClair"], 26) + _tube("tbc", CC["paroi"], CC["sangClair"], 13)
          + _tube("carotide", CC["paroi"], CC["sangClair"], 10) + _tube("sousClav", CC["paroi"], CC["sangClair"], 11)
          + _tube("aorte", CC["paroi"], CC["sangClair"], 26) + _tube("troncAP", CC["veine"], CC["veineClair"], 24))
    if coronaires:  # origine des coronaires sur la racine de l'aorte, par-dessus
        s += chemin("M212 166 L206 170", SANG, 4.6) + chemin("M214 166 L220 168", SANG, 5.6)
    return f'<g class="cy{" cy-lent" if lent else ""}">{s}</g>'


def nomc(x, y, t, cible, ancre="end", taille=8.5, couleur="#37474f"):
    """Nom dont la cible est donnée dans le repère du cœur."""
    return nom(x, y, t, conv(*cible) if cible else None, ancre, taille, couleur)


def noms_vaisseaux_haut():
    return (nomc(80, 14, "veine cave|supérieure", (118, -10))
            + nomc(80, 44, "artère pulmonaire|droite", (140, 82))
            + nomc(80, 262, "veine cave|inférieure", (107, 320))
            + nomc(398, 12, "crosse de l'aorte", (290, 40))
            + nomc(398, 28, "tronc pulmonaire", (204, 112))
            + nomc(398, 44, "artère pulmonaire gauche", (280, 92))
            + nomc(398, 60, "aorte descendante", (333, 110))
            + nomc(398, 78, "veines|pulmonaires", (360, 120)))


def noms_face():
    return (noms_vaisseaux_haut()
            + nomc(80, 88, "auricule|droite", (180, 120))
            + nomc(80, 120, "oreillette|droite", (100, 140), couleur=VEINE_FONCE)
            + nomc(80, 158, "artère|coronaire droite", (138, 184))
            + nomc(80, 200, "branche|marginale droite", (150, 250))
            + nomc(398, 108, "auricule gauche", (290, 148))
            + nomc(398, 130, "tronc commun", (226, 172))
            + nomc(398, 146, "artère circonflexe", (300, 170))
            + nomc(398, 162, "branche marginale", (332, 228))
            + nomc(398, 180, "branches diagonales", (280, 242))
            + nomc(398, 198, "artère interventriculaire|antérieure (IVA)", (231, 262))
            + nom(*conv(166, 236), "ventricule|droit", ancre="middle", couleur="#5d4037")
            + nom(*conv(300, 284), "ventricule|gauche", ancre="middle", couleur="#5d4037"))


def etiquettes_face():
    return noms("", noms_face())


def noms_coupe():
    return (noms_vaisseaux_haut()
            + nomc(80, 84, "oreillette|droite", (108, 140), couleur=VEINE_FONCE)
            + nomc(80, 116, "valve|pulmonaire", (169, 166))
            + nomc(80, 150, "valve|tricuspide", (148, 196))
            + nomc(80, 184, "piliers|et cordages", (140, 230))
            + nomc(80, 218, "ventricule droit|(paroi fine)", (136, 212), couleur=VEINE_FONCE)
            + nomc(398, 102, "oreillette|gauche", (290, 130), couleur=SANG_FONCE)
            + nomc(398, 130, "valve aortique", (216, 162))
            + nomc(398, 146, "valve mitrale", (273, 190))
            + nomc(398, 166, "septum|interventriculaire", (216, 246))
            + nomc(398, 196, "ventricule gauche|(paroi épaisse)", (304, 236), couleur=SANG_FONCE)
            + nomc(398, 226, "pointe (apex)", (296, 312)))


def flux_coronaires():
    return dans_cadre(flux(CD) + flux(FLUX_GAUCHE) + flux(CX) + flux(DIAG, "#fff", " lent"))


def territoires():
    return dans_cadre(f'<path d="{TERR_CD}" fill="#1e88e5" opacity=".28"/>'
                      f'<path d="{TERR_IVA}" fill="#fdd835" opacity=".38"/>'
                      f'<path d="{TERR_CX}" fill="#43a047" opacity=".32"/>')


P_TRICUSPIDE, P_PULMONAIRE, P_MITRALE, P_AORTIQUE = "tricuspide", "pulmonaire", "mitrale", "aortique"


def mini_coeur(x, y, cibles, echelle=0.22):
    """Le même cœur en coupe, en petit, dans un coin : montre où se trouve la valve opérée."""
    cd = COEUR["cadre"]
    marques = "".join(f'<circle cx="{COEUR["reperes"][c][0]}" cy="{COEUR["reperes"][c][1]}" r="22" fill="none" stroke="{ROUGE}" stroke-width="8" class="signal"/>' for c in cibles)
    lettres = "".join(f'<text x="{a}" y="{b}" text-anchor="middle" style="font:700 30px system-ui,Arial,sans-serif;fill:{c};paint-order:stroke;stroke:#fff;stroke-width:6px">{t}</text>'
                      for a, b, t, c in ((130, 150, "OD", VEINE_FONCE), (160, 246, "VD", VEINE_FONCE), (278, 145, "OG", SANG_FONCE), (272, 262, "VG", SANG_FONCE)))
    return (f'<g transform="translate({x} {y}) scale({echelle}) translate({-cd["x"]} {-cd["y"]})">'
            f'<rect x="{cd["x"]}" y="{cd["y"]}" width="{cd["l"]}" height="{cd["h"]}" rx="16" fill="#fff" stroke="#b0bec5" stroke-width="4"/>'
            + coeur_section(cycle=False, conduction=False) + lettres + marques + "</g>")


def signal_c(cible, r):
    x, y = conv(*COEUR["reperes"][cible]) if isinstance(cible, str) else conv(*cible)
    return cercle_signal(x, y, r)


# ------------------------------------------------------------------ fiche anatomie
def anatomie_coeur():
    S = COEUR["segments"]
    s = dans_cadre(coeur_section()) + noms("", noms_coupe())
    s += g("1", texte(200, 296, "bleu : sang pauvre en oxygène · rouge : sang riche en oxygène", taille=10))
    s += g("2", dans_cadre("".join(chevrons(d, BLEU) for d in S["caves"])) + signal_c((118, 10), 14) + signal_c((107, 310), 14))
    s += g("3", dans_cadre(chevrons(S["odVd"], BLEU)) + signal_c("tricuspide", 16))
    s += g("4", dans_cadre(chevrons(S["vdAp"], BLEU, 4)) + signal_c("pulmonaire", 12) + texte(200, 296, "vers les poumons", taille=10, couleur=VEINE_FONCE))
    s += g("5", dans_cadre(chevrons(S["vpOg"], ROUGE_FLUX)) + texte(200, 296, "retour des poumons", taille=10, couleur=SANG_FONCE))
    s += g("6", dans_cadre(chevrons(S["ogVg"], ROUGE_FLUX)) + signal_c("mitrale", 16) + texte(200, 296, "la paroi du VG est la plus épaisse", taille=10, couleur=SANG_FONCE))
    s += g("7", dans_cadre(chevrons(S["vgAo"], ROUGE_FLUX, 4)) + signal_c("aortique", 12) + texte(200, 296, "aorte → tout le corps", taille=10, couleur=SANG_FONCE))
    s += g("8", dans_cadre(fleches_cycle()) + texte(200, 296, "la circulation complète, au rythme du cœur", taille=10))
    return svg(s, "Anatomie du cœur et trajet du sang")


# ------------------------------------------------------------------ interventions cardiaques
def pontage_coronarien():
    s = dans_cadre(coeur_face()) + etiquettes_face()
    s += g("1", territoires() + flux_coronaires())
    plaque = f'<ellipse cx="232" cy="204" rx="5.5" ry="8" fill="{PLAQUE}" stroke="{PLAQUE_TRAIT}" stroke-width="1.5"/>'
    s += g("2-5", dans_cadre(plaque + flux(CD) + flux(CX) + flux("M220 168 L234 176 C233 184 233 190 232 196")))
    s += g("2-4", dans_cadre(f'<path d="{TERR_IVA}" fill="{ISCH}" opacity=".5" class="signal"/>'))
    s += g("2", texte(200, 296, "plaque sur l'IVA : son territoire manque d'oxygène (ischémie)", taille=10))
    s += g("3", '<rect x="300" y="232" width="98" height="52" rx="6" fill="#fff" opacity=".9"/>'
           + chemin("M306 244 Q340 232 376 244", "#d84315", 6) + texte(304, 258, "artère thoracique interne", "start", 8, "#bf360c")
           + chemin("M306 268 Q340 258 376 268", GREFFON, 6) + texte(304, 282, "ou veine saphène", "start", 8, GREFFON)
           + texte(150, 296, "greffons possibles", taille=10))
    pont = "M300 -12 C302 60 280 150 232 238"
    s += g("4-5", dans_cadre(chemin(pont, "#bf360c", 7, ' pathLength="1" class="trace"') + chemin(pont, "#ff8a65", 3.2, ' pathLength="1" class="trace"')
                             + '<circle cx="232" cy="238" r="5" fill="none" stroke="#263238" stroke-width="1.6"/>'))
    s += g("4", texte(200, 296, "anastomose : le pont est cousu sur l'IVA après la plaque", taille=10))
    s += g("5", dans_cadre(flux(pont) + flux("M232 238 C236 262 248 290 268 314") + f'<path d="{TERR_IVA}" fill="#fdd835" opacity=".3"/>')
           + texte(200, 296, "le sang contourne la plaque : la paroi antérieure est de nouveau irriguée", taille=9.5, couleur=VERT))
    return svg(s, "Pontage aorto-coronarien")


def coronarographie():
    s = dans_cadre(coeur_face()) + etiquettes_face()
    s += g("1-2", flux_coronaires())
    catheter = "M334 340 L332 76 C326 52 306 38 272 36 C236 34 204 56 206 100 C208 124 212 148 216 160 L220 168"
    s += g("2-5", dans_cadre(chemin(catheter, "#fff", 7, ' pathLength="1" class="trace"') + chemin(catheter, "#212121", 3.5, ' pathLength="1" class="trace"')))
    s += g("2", texte(200, 296, "cathéter par l'artère du poignet ou de l'aine, jusqu'à l'aorte", taille=9.5, couleur="#212121"))
    s += g("3", signal_c((220, 168), 8) + texte(200, 296, "entrée (ostium) de la coronaire gauche", taille=10))
    opacifie = "".join(chemin(d, "#ffd54f", l) for d, l in ((TC, 8), (IVA, 7), (CX, 6), (DIAG, 4.5), (DIAG2, 3.5), (MARGINALE, 4)))
    s += g("4-5", dans_cadre(opacifie))
    s += g("4", texte(200, 296, "le produit de contraste dessine les artères aux rayons X", taille=10, couleur="#8a6d00"))
    s += g("5", dans_cadre(f'<ellipse cx="232" cy="226" rx="12" ry="10" fill="none" stroke="{ROUGE}" stroke-width="3" class="signal"/>')
           + texte(200, 296, "un rétrécissement apparaît comme un amincissement", taille=10, couleur=ROUGE))
    return svg(s, "Coronarographie")


def greffe_cardiaque():
    s = ""
    s += g("1-2", dans_cadre('<g transform="translate(220 170) scale(1.06) translate(-220 -170)">' + coeur_face(pale=True, lent=True) + "</g>"))
    s += g("1", texte(200, 296, "cœur malade, dilaté, qui pompe mal", taille=10, couleur="#5d4037"))
    boite = ('<rect x="304" y="210" width="92" height="84" rx="10" fill="#e3f2fd" stroke="#64b5f6" stroke-width="2"/>'
             f'<g transform="translate(350 262) scale(.17) translate(-220 -170)"><path d="{GEO["contour"]}" fill="#e39b8d" stroke="{MUSCLE_TRAIT}" stroke-width="6"/></g>'
             + texte(350, 224, "cœur du donneur", taille=9))
    s += g("2-3", boite)
    moignons = (chemin("M118 -30 L118 92", CC["veine"], 26) + chemin("M107 340 L108 200", CC["veine"], 26)
                + chemin("M208 130 C205 112 206 104 206 100 C204 56 236 34 272 36 C306 38 326 52 332 76 L334 340", SANG, 26)
                + chemin("M196 120 C206 108 220 94 238 88", CC["veine"], 24) + chemin(GEO["apGauche"], CC["veine"], 15) + chemin(GEO["apDroite"], CC["veine"], 15)
                + chemin("M380 118 L324 121", CC["paroi"], 13) + chemin("M380 152 L324 154", CC["paroi"], 13)
                + chemin(GEO["tbc"], CC["paroi"], 13) + chemin(GEO["carotide"], CC["paroi"], 10) + chemin(GEO["sousClav"], CC["paroi"], 11))
    s += g("3", dans_cadre(moignons + f'<path d="{GEO["contour"]}" fill="none" stroke="#bcaaa4" stroke-width="2.5" stroke-dasharray="6 6"/>')
           + texte(*conv(220, 230), "cœur malade retiré", couleur="#5d4037"))
    s += noms("3", noms_vaisseaux_haut())
    s += g("4-5", '<g class="glisse" style="--dx:150px;--dy:80px">' + dans_cadre(coeur_face()) + "</g>")
    sutures = [(118, 92), (108, 200), (208, 130), (196, 120), (324, 121), (324, 154)]
    s += g("4", dans_cadre("".join(f'<line x1="{x - 12}" y1="{y}" x2="{x + 12}" y2="{y}" stroke="#212121" stroke-width="3" stroke-dasharray="3 3"/>' for x, y in sutures))
           + texte(200, 296, "sutures : veines caves, oreillette gauche, aorte, artère pulmonaire", taille=9.5, couleur=VERT))
    s += noms("5", noms_face())
    s += g("5", flux_coronaires() + dans_cadre(chevrons(FLUX_AORTE, ROUGE_FLUX, 4)) + texte(200, 296, "le nouveau cœur bat", taille=10, couleur=VERT))
    return svg(s, "Greffe cardiaque")


def heartmate():
    cadre = (40, 30, 0.7)
    pompe = (f'<path d="M302 300 L306 330" stroke="{METAL}" stroke-width="12" stroke-linecap="round"/>'
             f'<circle cx="308" cy="350" r="22" fill="{PROTH}" stroke="#263238" stroke-width="3"/><circle cx="308" cy="350" r="9" fill="#eceff1"/>')
    greffon = "M290 360 C200 384 146 322 152 262 C156 214 182 152 204 118"
    s = dans_cadre(coeur_section(pale=True, dilate=True, lent=True, conduction=False), cadre)
    s += noms("", nom(*conv(130, 140, cadre), "OD", ancre="middle", taille=10, couleur=VEINE_FONCE),
              nom(*conv(170, 236, cadre), "VD", ancre="middle", taille=10, couleur=VEINE_FONCE),
              nom(*conv(278, 140, cadre), "OG", ancre="middle", taille=10, couleur=SANG_FONCE),
              nom(*conv(262, 252, cadre), "VG", ancre="middle", taille=10, couleur=SANG_FONCE),
              nom(398, 20, "aorte", conv(290, 40, cadre), "end", 9),
              nom(70, 20, "veine cave|supérieure", conv(118, 0, cadre), "end", 9))
    s += g("1", dans_cadre(chevrons(COEUR["flux"][5]["d"], ROUGE_FLUX, 2, 3.2), cadre))
    s += g("2-5", dans_cadre(pompe, cadre))
    s += g("3-5", dans_cadre(chemin(greffon, "#90a4ae", 10, ' pathLength="1" class="trace"'), cadre))
    s += g("3-5", dans_cadre(chevrons("M290 270 L302 300 L306 332", ROUGE_FLUX, 2) + chevrons(greffon, ROUGE_FLUX, 4, 2.2)
                             + chevrons(FLUX_AORTE[FLUX_AORTE.index("C206"):].replace("C206 100", "M206 100", 1) if False else "M206 100 C204 56 236 34 272 36 C306 38 326 52 332 76 L334 220", ROUGE_FLUX, 3), cadre))
    s += noms("2-5", nom(372, 196, "pointe du cœur|(apex)", conv(300, 318, cadre), "middle"))
    s += g("1", texte(200, 296, "le VG est dilaté et pompe trop faiblement", taille=10, couleur="#5d4037"))
    s += g("2", texte(200, 296, "pompe fixée à la pointe du VG", taille=10))
    s += g("3", texte(200, 296, "tube de sortie cousu sur l'aorte", taille=10))
    px, py = conv(308, 350, cadre)
    s += g("4-5", chemin(f"M{px + 10} {py} Q{px + 50} {py + 14} 330 276", "#263238", 3, ' pathLength="1" class="trace"')
           + '<rect x="322" y="252" width="44" height="28" rx="5" fill="#eceff1" stroke="#263238" stroke-width="2"/>'
           + '<rect x="372" y="240" width="16" height="22" rx="3" fill="#ffcc80" stroke="#8d6e63"/><rect x="372" y="266" width="16" height="22" rx="3" fill="#ffcc80" stroke="#8d6e63"/>')
    s += g("4", texte(344, 246, "contrôleur", taille=9) + texte(380, 234, "batteries", taille=8.5) + texte(160, 296, "câble à travers la peau", taille=10))
    s += g("5", texte(160, 296, "la pompe aide le VG en continu", taille=10, couleur=VERT))
    return svg(s, "Assistance ventriculaire gauche HeartMate")


# ------------------------------------------------------------------ vues agrandies des valves
def racine(cx=200, larg=80, vy=170, haut=30, aorte=SANG_CLAIR, paroi=PAROI, ventricule=True, dilatee=False):
    """Racine aortique en coupe longitudinale : chambre de chasse du VG (septum épais, feuillet antérieur mitral),
    anneau, sinus de Valsalva bombés, jonction sino-tubulaire, aorte ascendante."""
    x1, x2 = cx - larg / 2, cx + larg / 2
    s = ""
    if ventricule:
        s += (f'<path d="M{x1} {vy} C{x1-40} {vy+10} {x1-58} 250 {cx-8} 292 C{x2+62} 290 {x2+58} {vy+18} {x2} {vy} Z" '
              f'fill="{MUSCLE}" stroke="{MUSCLE_TRAIT}" stroke-width="2"/>'
              f'<path d="M{x1+5} {vy+5} C{x1-12} {vy+22} {x1-22} 252 {cx-6} 270 C{x2+34} 266 {x2+30} {vy+24} {x2-5} {vy+5} Z" '
              f'fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="1.2"/>'
              # feuillet antérieur de la valve mitrale, en continuité avec l'anneau aortique
              + chemin(f"M{x2-4} {vy+6} Q{x2+10} {vy+40} {x2-4} {vy+64}", VALVE_TRAIT, 4) + chemin(f"M{x2-4} {vy+6} Q{x2+10} {vy+40} {x2-4} {vy+64}", VALVE, 2))
    w, stj = (30, vy - 78) if dilatee else (13, vy - 48)
    if dilatee:
        corps = (f'M{x1} {haut} L{x1} {stj} C{x1-w} {stj+6} {x1-w-4} {vy-10} {x1} {vy} L{x2} {vy} '
                 f'C{x2+w+4} {vy-10} {x2+w} {stj+6} {x2} {stj} L{x2} {haut} Z')
    else:
        corps = (f'M{x1+2} {haut} L{x1+2} {stj} C{x1-w} {stj+8} {x1-w} {vy-8} {x1} {vy} L{x2} {vy} '
                 f'C{x2+w} {vy-8} {x2+w} {stj+8} {x2-2} {stj} L{x2-2} {haut} Z')
    s += f'<path d="{corps}" fill="{aorte}" stroke="{paroi}" stroke-width="3"/>'
    s += f'<path d="M{x1+2} {stj} L{x2-2} {stj}" stroke="{paroi}" stroke-width="1" stroke-dasharray="3 3" opacity=".6"/>'
    return s


def cuspides(cx=200, larg=80, vy=170, couleur="#f4e3c8", trait="#b48a5a", raide=False, epais=False):
    """Deux sigmoïdes vues en coupe : fermées, elles forment des poches bombées vers le ventricule ;
    à l'éjection, elles se plaquent contre les sinus (animation CSS)."""
    x1, x2 = cx - larg / 2, cx + larg / 2
    r = " raide" if raide else ""
    e = 6 if epais else 0
    gch = (f'<path d="M{x1} {vy} C{x1+larg*0.12} {vy+14+e} {cx-larg*0.12} {vy+12+e} {cx-1} {vy-4} '
           f'C{cx-larg*0.16} {vy+2} {x1+larg*0.16} {vy+4} {x1} {vy} Z" fill="{couleur}" stroke="{trait}" stroke-width="2" class="cuspe-g{r}"/>')
    drt = (f'<path d="M{x2} {vy} C{x2-larg*0.12} {vy+14+e} {cx+larg*0.12} {vy+12+e} {cx+1} {vy-4} '
           f'C{cx+larg*0.16} {vy+2} {x2-larg*0.16} {vy+4} {x2} {vy} Z" fill="{couleur}" stroke="{trait}" stroke-width="2" class="cuspe-d{r}"/>')
    return gch + drt + f'<circle cx="{x1}" cy="{vy}" r="2.2" fill="{trait}"/><circle cx="{x2}" cy="{vy}" r="2.2" fill="{trait}"/>'


def vue_dessus(x=348, y=48, r=24, raide=False, couleur="#f4e3c8", trait="#b48a5a", titre="vue du dessus"):
    """Valve aortique vue du dessus (petit axe) : trois sigmoïdes qui se ferment en « Y » et s'ouvrent en triangle."""
    import math
    def pt(a, k):
        return x + k * r * math.cos(math.radians(a)), y + k * r * math.sin(math.radians(a))
    anneau = f'<circle cx="{x}" cy="{y}" r="{r+3}" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="2.5"/>'
    ferme = f'<circle cx="{x}" cy="{y}" r="{r}" fill="{couleur}" stroke="{trait}" stroke-width="1.5"/>'
    ferme += "".join(chemin(f"M{x} {y} L{pt(a, 1)[0]:.1f} {pt(a, 1)[1]:.1f}", trait, 1.6) for a in (-90, 30, 150))
    k = 0.22 if raide else 0.62
    tri = " ".join(f"{pt(a, k)[0]:.1f},{pt(a, k)[1]:.1f}" for a in (90, 210, 330))
    ouvert = f'<circle cx="{x}" cy="{y}" r="{r}" fill="{couleur}" stroke="{trait}" stroke-width="1.5"/>'
    ouvert += f'<polygon points="{tri}" fill="{SANG_CLAIR}" stroke="{trait}" stroke-width="1.5" stroke-linejoin="round"/>'
    ouvert += "".join(chemin(f"M{pt(a, k)[0]:.1f} {pt(a, k)[1]:.1f} L{pt(a, 1)[0]:.1f} {pt(a, 1)[1]:.1f}", trait, 1.2) for a in (90, 210, 330))
    ostia = "".join(f'<circle cx="{pt(a, 1.12)[0]:.1f}" cy="{pt(a, 1.12)[1]:.1f}" r="2.6" fill="{SANG}"/>' for a in (-150, -30))
    return (anneau + f'<g class="so-ferme">{ferme}</g><g class="so-ouvert">{ouvert}</g>' + ostia
            + texte(x, y + r + 14, titre, taille=8.5, couleur="#455a64", gras=False))


def calcaires(cx=200, vy=170):
    return "".join(f'<circle cx="{cx+dx}" cy="{vy+dy}" r="2.6" fill="#8d6e1c"/>' for dx, dy in [(-28, 7), (-18, 11), (22, 9), (30, 6)])


def flux_vertical(cx=200, bas=255, haut=34, extra=""):
    return flux(f"M{cx} {bas} L{cx} {haut}", SANG_FONCE, extra)


def anneau_prothese(cx=200, larg=80, vy=170):
    return f'<ellipse cx="{cx}" cy="{vy+4}" rx="{larg/2+3}" ry="7" fill="none" stroke="{PROTH}" stroke-width="5"/>'


def coronaires_racine(cx=200, larg=80, y=140, couleur=SANG):
    """Ostia coronaires dans les sinus droit (à gauche de l'écran) et gauche (à droite)."""
    x1, x2 = cx - larg / 2 - 10, cx + larg / 2 + 10
    return (chemin(f"M{x1} {y} Q{x1-26} {y-10} {x1-52} {y+16}", couleur, 6)
            + chemin(f"M{x2} {y} Q{x2+26} {y-10} {x2+52} {y+16}", couleur, 6)
            + f'<circle cx="{x1+2}" cy="{y}" r="3.5" fill="{SANG_FONCE}"/><circle cx="{x2-2}" cy="{y}" r="3.5" fill="{SANG_FONCE}"/>')


def tube_prothese(cx=200, larg=80, haut=30, bas=172):
    x1 = cx - larg / 2
    stries = "".join(f'<line x1="{x1}" y1="{y}" x2="{x1+larg}" y2="{y}" stroke="#90a4ae" stroke-width="1.2"/>' for y in range(haut + 10, bas, 9))
    return f'<rect x="{x1}" y="{haut}" width="{larg}" height="{bas-haut}" fill="{PROTH_CLAIR}" stroke="{PROTH}" stroke-width="3"/>' + stries


def legendes_racine(cx=200):
    return noms("", nom(cx, 22, "aorte ascendante", ancre="middle", taille=10),
                nom(cx - 6, 248, "ventricule gauche", ancre="middle", taille=10),
                nom(396, 276, "myocarde", (276, 250), "end"),
                nom(96, 104, "jonction|sino-tubulaire", (162, 122), "end"),
                nom(96, 140, "sinus|de Valsalva", (152, 150), "end"),
                nom(96, 178, "valve aortique|(sigmoïdes)", (176, 178), "end"),
                nom(96, 214, "anneau|aortique", (160, 170), "end"),
                nom(96, 252, "septum|interventriculaire", (140, 232), "end"),
                nom(396, 222, "valve mitrale|(feuillet antérieur)", (246, 210), "end"))


def lv_sous_racine():
    return (f'<path d="M160 170 C115 182 110 280 200 290 C290 280 285 182 240 170" fill="{MUSCLE}" stroke="{MUSCLE_TRAIT}" stroke-width="2"/>'
            f'<path d="M166 174 C130 186 126 268 200 276 C274 268 270 186 234 174" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="1.2"/>')


def remplacement_valve_aortique():
    s = racine() + legendes_racine() + mini_coeur(2, 4, [P_AORTIQUE])
    s += coronaires_racine()
    s += g("1", cuspides() + vue_dessus() + flux_vertical() + texte(312, 110, "valve saine :", taille=10)
           + texte(312, 122, "s'ouvre largement", taille=10))
    s += g("2", cuspides(couleur="#e8d9a8", trait="#8d6e1c", raide=True, epais=True) + calcaires()
           + vue_dessus(raide=True, couleur="#e8d9a8", trait="#8d6e1c") + flux_vertical(extra=" lent")
           + texte(312, 110, "rétrécissement", couleur="#8d6e1c") + texte(312, 124, "valve calcifiée, ouverture réduite", taille=9))
    s += g("3", '<path d="M160 170 L240 170" stroke="#a75b50" stroke-width="2" stroke-dasharray="4 4"/>'
           + texte(312, 110, "valve retirée,") + texte(312, 124, "anneau décalcifié", taille=10))
    s += g("4-5", anneau_prothese() + cuspides(couleur="#c8e6c9", trait=VERT) + vue_dessus(couleur="#c8e6c9", trait=VERT))
    s += g("4", texte(312, 110, "prothèse cousue", couleur=VERT) + texte(312, 124, "sur l'anneau", taille=10)
           + "".join(f'<line x1="{x}" y1="164" x2="{x}" y2="180" stroke="#263238" stroke-width="1.4"/>' for x in (160, 170, 230, 240)))
    s += g("5", flux_vertical() + texte(312, 110, "flux normal rétabli", couleur=VERT))
    return svg(s, "Remplacement de la valve aortique")


def ross():
    s = racine(cx=120, larg=64, vy=170) + racine(cx=290, larg=56, vy=150, haut=30, aorte=VEINE_CLAIR, paroi=VEINE, ventricule=False)
    s += (f'<path d="M262 150 C232 170 236 260 290 285 C344 260 348 170 318 150" fill="{MUSCLE}" stroke="{MUSCLE_TRAIT}" stroke-width="2"/>'
          f'<path d="M267 154 C244 172 248 250 290 270 C332 250 336 172 313 154" fill="{VEINE_CLAIR}" stroke="{VEINE}" stroke-width="1.2"/>')
    s += noms("", nom(120, 22, "aorte", ancre="middle", taille=10), nom(290, 22, "artère pulmonaire", ancre="middle", taille=10),
              nom(120, 246, "ventricule|gauche", ancre="middle"), nom(290, 238, "ventricule|droit", ancre="middle"))
    s += noms("1", nom(40, 140, "valve|aortique", (102, 176), "middle"), nom(380, 120, "valve|pulmonaire", (306, 156), "end"))
    s += mini_coeur(150, 28, [P_AORTIQUE, P_PULMONAIRE])
    s += g("1", cuspides(120, 64, 170) + flux_vertical(120))
    s += g("1-3", cuspides(290, 56, 150, couleur="#e3eaff", trait=VEINE) + flux("M290 250 L290 34", VEINE_FONCE))
    s += g("2", cuspides(120, 64, 170, couleur="#e8d9a8", trait="#8d6e1c", raide=True, epais=True)
           + calcaires(120) + texte(120, 205, "valve aortique malade", taille=10))
    s += g("3", '<path d="M88 170 L152 170" stroke="#a75b50" stroke-width="2" stroke-dasharray="4 4"/>' + texte(120, 205, "valve aortique retirée", taille=10))
    s += g("4-6", '<g class="glisse" style="--dx:170px;--dy:-20px">' + cuspides(120, 64, 170, couleur="#e3eaff", trait=VEINE) + "</g>")
    s += g("4", '<path d="M262 150 L318 150" stroke="#a75b50" stroke-width="2" stroke-dasharray="4 4"/>'
           + texte(205, 140, "valve pulmonaire", taille=10) + texte(205, 152, "déplacée →", taille=10))
    s += g("5-6", cuspides(290, 56, 150, couleur="#e1bee7", trait="#7b1fa2"))
    s += g("5", texte(290, 205, "homogreffe humaine", taille=10, couleur="#7b1fa2"))
    s += g("6", flux_vertical(120) + flux("M290 250 L290 34", VEINE_FONCE))
    return svg(s, "Intervention de Ross")


def bentall():
    s = lv_sous_racine() + noms("", nom(200, 250, "ventricule gauche", ancre="middle", taille=10)) + mini_coeur(2, 4, [P_AORTIQUE])
    s += noms("1-4,6", nom(200, 22, "aorte", ancre="middle", taille=10))
    s += noms("1", nom(60, 182, "artère coronaire|droite", (120, 134), "middle"), nom(340, 182, "artère coronaire|gauche", (280, 134), "middle"),
              nom(110, 112, "valve|aortique", (176, 178), "end"))
    s += g("1", racine(ventricule=False) + coronaires_racine() + cuspides() + flux_vertical()
           + texte(320, 70, "racine de l'aorte") + texte(320, 84, "et artères coronaires", taille=10))
    s += g("2", racine(ventricule=False, dilatee=True) + coronaires_racine(larg=110)
           + cuspides(couleur="#e8d9a8", trait="#8d6e1c", raide=True, epais=True) + texte(320, 70, "racine et valve malades"))
    s += g("3", f'<rect x="160" y="30" width="80" height="46" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="3"/>'
           + '<path d="M160 170 L240 170" stroke="#a75b50" stroke-width="2" stroke-dasharray="4 4"/>'
           + chemin("M100 128 Q76 122 54 148", SANG, 6) + chemin("M300 128 Q324 122 346 148", SANG, 6)
           + f'<circle cx="100" cy="128" r="8" fill="none" stroke="{SANG}" stroke-width="2.5"/><circle cx="300" cy="128" r="8" fill="none" stroke="{SANG}" stroke-width="2.5"/>'
           + texte(200, 120, "racine et valve retirées") + texte(200, 136, "coronaires détachées", taille=10))
    s += g("4-6", f'<rect x="160" y="30" width="80" height="46" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="3"/>'
           + '<g class="glisse" style="--dy:-60px">' + tube_prothese(haut=76) + anneau_prothese() + cuspides(couleur="#c8e6c9", trait=VERT) + "</g>")
    s += g("4", chemin("M100 128 Q76 122 54 148", SANG, 6) + chemin("M300 128 Q324 122 346 148", SANG, 6)
           + texte(320, 60, "tube avec valve", couleur=PROTH))
    s += g("5-6", chemin("M160 128 Q120 122 54 148", SANG, 6, ' pathLength="1" class="trace"')
           + chemin("M240 128 Q280 122 346 148", SANG, 6, ' pathLength="1" class="trace"'))
    s += g("5", texte(290, 20, "coronaires réimplantées sur le tube", taille=10))
    s += g("6", flux_vertical() + flux("M160 128 Q120 122 54 148") + flux("M240 128 Q280 122 346 148"))
    return svg(s, "Intervention de Bentall")


def tirone_david():
    s = lv_sous_racine() + noms("", nom(200, 250, "ventricule gauche", ancre="middle", taille=10),
                                 nom(200, 22, "aorte", ancre="middle", taille=10),
                                 nom(110, 196, "valve aortique|du patient", (176, 178), "end")) + mini_coeur(2, 4, [P_AORTIQUE])
    s += g("1", racine(ventricule=False, dilatee=True) + cuspides() + texte(320, 70, "racine dilatée")
           + texte(320, 84, "valve du patient saine", taille=10, couleur=VERT))
    s += g("2", f'<rect x="160" y="30" width="80" height="46" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="3"/>'
           + f'<path d="M128 100 C130 140 150 165 160 170 M272 100 C270 140 250 165 240 170" fill="none" stroke="{PAROI}" stroke-width="2" stroke-dasharray="4 4"/>'
           + cuspides() + texte(320, 70, "paroi dilatée retirée") + texte(320, 84, "valve conservée", taille=10, couleur=VERT))
    s += g("3-5", f'<rect x="160" y="30" width="80" height="46" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="3"/>'
           + '<g class="glisse" style="--dy:-70px">' + tube_prothese(haut=76) + "</g>")
    s += g("3", cuspides() + texte(320, 70, "tube prothétique", couleur=PROTH) + texte(320, 84, "placé autour de la valve", taille=10))
    s += g("4-5", cuspides())
    s += g("4", texte(320, 70, "valve fixée", couleur=VERT) + texte(320, 84, "dans le tube", taille=10)
           + "".join(f'<line x1="{x}" y1="166" x2="{x+4}" y2="176" stroke="#263238" stroke-width="1.5"/>' for x in (164, 174, 226, 236)))
    s += g("5", flux_vertical())
    return svg(s, "Intervention de Tirone David")


def endocardite():
    s = racine() + legendes_racine() + mini_coeur(2, 4, [P_AORTIQUE])
    s += g("1", cuspides() + flux_vertical() + texte(312, 110, "valve aortique", taille=10))
    s += g("2", cuspides() + "".join(
        f'<circle cx="{x}" cy="{y}" r="3.2" fill="{LESION}" class="pulse"/>' for x, y in [(172, 182), (182, 186), (222, 184), (230, 180), (193, 179)])
           + texte(312, 110, "bactéries", couleur=LESION))
    s += g("3", '<path d="M160 170 Q170 190 178 178 L186 184" fill="#efe0cc" stroke="#8d6e63" stroke-width="2"/>'
           '<path d="M240 170 Q226 186 218 176" fill="#efe0cc" stroke="#8d6e63" stroke-width="2"/>'
           f'<ellipse cx="190" cy="186" rx="10" ry="7" fill="{LESION}" opacity=".85"/>'
           + flux_vertical(extra=" lent") + chemin("M200 175 L200 235", "#e53935", 2, ' stroke-dasharray="3 4"')
           + texte(312, 110, "valve détruite") + texte(312, 126, "le sang reflue", taille=10))
    s += g("4-5", anneau_prothese() + cuspides(couleur="#c8e6c9", trait=VERT))
    s += g("4", texte(312, 110, "valve réparée", couleur=VERT) + texte(312, 126, "ou remplacée", couleur=VERT))
    s += g("5", flux_vertical())
    return svg(s, "Chirurgie de l'endocardite")


# ================================================================== VAISSEAUX
# ---------- paroi artérielle en coupe longitudinale (adventice, média, intima)
Y0, R = 150, 26


def artere(x1=10, x2=390, ouverte=False):
    s = f'<rect x="{x1}" y="{Y0-R}" width="{x2-x1}" height="{2*R}" fill="{SANG_CLAIR}"/>'
    for y, sens in ((Y0 - R, -1), (Y0 + R, 1)):
        if ouverte and sens == -1:
            continue
        haut = y if sens == 1 else y - 14
        s += f'<rect x="{x1}" y="{haut}" width="{x2-x1}" height="14" fill="#e8a39a"/>'
        s += f'<line x1="{x1}" y1="{y + 14*sens}" x2="{x2}" y2="{y + 14*sens}" stroke="#d7b98e" stroke-width="3"/>'
        s += f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#f1e3c0" stroke-width="2"/>'
    return s


def legende_paroi():
    return noms("", nom(18, 206, "intima (couche interne)", (40, Y0 + R + 1)),
                nom(170, 206, "média (muscle)", (186, Y0 + R + 8)),
                nom(280, 206, "adventice (couche externe)", (300, Y0 + R + 14)),
                nom(16, 141, "lumière (le sang circule ici)", taille=8, couleur="#7f1010"))


def plaque(x=200, larg=90, haut=16, complete=False):
    h = R if complete else haut
    return (f'<path d="M{x-larg/2} {Y0-R} Q{x} {Y0-R+2*h} {x+larg/2} {Y0-R} Z" fill="{PLAQUE}" stroke="{PLAQUE_TRAIT}" stroke-width="1.5"/>'
            f'<path d="M{x-larg/2} {Y0+R} Q{x} {Y0+R-2*h} {x+larg/2} {Y0+R} Z" fill="{PLAQUE}" stroke="{PLAQUE_TRAIT}" stroke-width="1.5"/>')


def flux_h(x1, x2, extra=""):
    return flux(f"M{x1} {Y0} L{x2} {Y0}", SANG_FONCE, extra)


def stent(x1, x2, r=R - 3):
    """Stent : treillis métallique en losanges."""
    s = ""
    pas = 12
    for x in range(x1, x2 - pas + 1, pas):
        h = pas / 2
        s += chemin(f"M{x} {Y0-r} L{x+h} {Y0} L{x} {Y0+r} M{x+h} {Y0} L{x+pas} {Y0-r} M{x+h} {Y0} L{x+pas} {Y0+r}", METAL, 1.6)
    s += chemin(f"M{x1} {Y0-r} L{x2} {Y0-r} M{x1} {Y0+r} L{x2} {Y0+r}", METAL, 2)
    return s


def endarteriectomie():
    s = artere(ouverte=True) + legende_paroi()
    s += g("1,4", f'<rect x="10" y="{Y0-R-14}" width="380" height="14" fill="#e8a39a"/>'
           f'<line x1="10" y1="{Y0-R-14}" x2="390" y2="{Y0-R-14}" stroke="#d7b98e" stroke-width="3"/>'
           f'<line x1="10" y1="{Y0-R}" x2="390" y2="{Y0-R}" stroke="#f1e3c0" stroke-width="2"/>')
    paroi_ouverte = (f'<rect x="10" y="{Y0-R-14}" width="140" height="14" fill="#e8a39a"/><rect x="250" y="{Y0-R-14}" width="140" height="14" fill="#e8a39a"/>'
                     f'<path d="M150 {Y0-R-14} Q158 {Y0-R-56} 186 {Y0-R-62} L188 {Y0-R-50} Q166 {Y0-R-44} 162 {Y0-R} Z" fill="#e8a39a" stroke="#d7b98e"/>'
                     f'<path d="M250 {Y0-R-14} Q242 {Y0-R-56} 214 {Y0-R-62} L212 {Y0-R-50} Q234 {Y0-R-44} 238 {Y0-R} Z" fill="#e8a39a" stroke="#d7b98e"/>')
    s += g("2-3", paroi_ouverte)
    s += g("1-2", plaque(200, 100, 18) + flux_h(15, 385, " lent"))
    s += g("1", texte(200, 234, "plaque dans la paroi : le passage du sang est rétréci"))
    s += g("2", texte(200, 234, "l'artère est ouverte sur sa longueur") + texte(310, 60, "incision", taille=10, couleur=ROUGE))
    s += g("3", '<g class="glisse" style="--dy:70px">' + f'<path d="M152 40 Q200 12 248 40 Q200 30 152 40 Z" fill="{PLAQUE}" stroke="{PLAQUE_TRAIT}"/>'
           + f'<path d="M152 48 Q200 72 248 48 Q200 60 152 48 Z" fill="{PLAQUE}" stroke="{PLAQUE_TRAIT}"/></g>'
           + texte(200, 234, "la plaque est retirée avec la couche interne"))
    s += g("4", flux_h(15, 385) + "".join(f'<path d="M{x} {Y0-R-18} l6 22" stroke="#263238" stroke-width="1.8"/>' for x in range(156, 246, 10))
           + texte(200, 234, "artère refermée : le sang passe"))
    return svg(s, "Endartériectomie")


def angioplastie():
    s = artere() + legende_paroi()
    s += g("1-2", plaque(200, 90, 16) + flux_h(15, 385, " lent"))
    s += g("1", texte(200, 234, "artère rétrécie par une plaque"))
    s += g("2-3", chemin("M0 150 L300 150", "#212121", 1.5, ' pathLength="1" class="trace"'))
    s += g("2", '<rect x="168" y="146" width="64" height="8" rx="4" fill="#90caf9" stroke="#1565c0"/>'
           + texte(200, 234, "ballonnet dégonflé amené au rétrécissement"))
    s += g("3", plaque(200, 100, 6) + '<ellipse cx="200" cy="150" rx="38" ry="18" fill="#90caf9" stroke="#1565c0" stroke-width="2" class="gonfle"/>'
           + texte(200, 234, "ballonnet gonflé : la plaque est écrasée"))
    s += g("4-5", plaque(200, 100, 6) + stent(158, 242, 20))
    s += g("4", texte(200, 234, "stent (treillis métallique) laissé en place"))
    s += g("5", flux_h(15, 385) + texte(200, 234, "l'artère reste ouverte"))
    return svg(s, "Angioplastie et stent")


def fogarty():
    s = artere() + legende_paroi()
    caillot = f'<path d="M215 128 C235 120 262 126 272 140 C280 158 262 176 240 172 C220 176 204 164 208 148 C206 138 210 132 215 128 Z" fill="{CAILLOT}"/>'
    s += g("1-3", caillot + flux_h(15, 200))
    s += g("1", texte(240, 234, "caillot récent qui bouche l'artère", couleur=CAILLOT))
    s += g("2-3", chemin("M40 150 L322 150", "#212121", 2.5, ' pathLength="1" class="trace"'))
    s += g("2", texte(200, 234, "la sonde passe au-delà du caillot"))
    s += g("3", '<ellipse cx="314" cy="150" rx="14" ry="19" fill="#90caf9" stroke="#1565c0" stroke-width="2" class="gonfle"/>' + texte(314, 100, "ballonnet gonflé"))
    s += g("4", '<g class="glisse" style="--dx:230px">' + chemin("M40 150 L84 150", "#212121", 2.5)
           + '<ellipse cx="84" cy="150" rx="14" ry="19" fill="#90caf9" stroke="#1565c0" stroke-width="2"/>'
           + '<g transform="translate(-160 0)">' + caillot + "</g></g>" + texte(200, 234, "en reculant, la sonde ramène le caillot"))
    s += g("5", flux_h(15, 385) + texte(200, 234, "le sang circule de nouveau"))
    return svg(s, "Embolectomie à la sonde de Fogarty")


# ---------- aorte abdominale (vue de face)
def aorte_abdo_base():
    s = ('<path d="M70 52 C48 56 44 96 58 118 C70 132 92 126 94 108 C88 98 88 80 94 72 C92 56 82 50 70 52 Z" fill="#c98a7a" stroke="#8d5a4a" stroke-width="1.5"/>'
         '<path d="M330 40 C352 44 356 84 342 106 C330 120 308 114 306 96 C312 86 312 68 306 60 C308 44 318 38 330 40 Z" fill="#c98a7a" stroke="#8d5a4a" stroke-width="1.5"/>')
    s += chemin("M200 76 Q150 80 94 90", SANG, 7) + chemin("M200 68 Q250 62 306 76", SANG, 7)   # artères rénales
    s += chemin("M200 22 Q222 16 236 6", SANG, 7) + chemin("M200 42 Q226 42 244 32", SANG, 7)   # tronc cœliaque, mésentérique sup.
    s += chemin("M200 214 Q170 250 132 300", SANG, 18) + chemin("M200 214 Q230 250 268 300", SANG, 18)  # iliaques communes
    s += chemin("M200 0 L200 220", SANG, 26)
    return s


SAC = ('<path d="M187 98 C150 108 144 140 150 168 C156 196 176 210 187 212 L213 212 C224 210 244 196 250 168 '
       'C256 140 250 108 213 98 Z" fill="#e57373" stroke="#b71c1c" stroke-width="2.5"/>')


def anevrisme():
    s = aorte_abdo_base()
    s += noms("", nom(66, 146, "rein droit", ancre="middle", taille=10), nom(330, 132, "rein gauche", ancre="middle", taille=10),
              nom(396, 10, "tronc cœliaque", (234, 8), "end"),
              nom(396, 25, "artère mésentérique|supérieure", (242, 33), "end"),
              nom(130, 62, "artère rénale|droite", (140, 84), "middle"),
              nom(268, 92, "artère rénale|gauche", (272, 70), "middle"),
              nom(120, 178, "aorte|abdominale", (187, 172), "end"),
              nom(86, 248, "artère iliaque|commune droite", (164, 258), "end"),
              nom(314, 248, "artère iliaque|commune gauche", (236, 258)))
    s += g("1", flux("M200 2 L200 214") + flux("M200 214 Q170 250 132 298") + flux("M200 214 Q230 250 268 298"))
    s += g("2,4", SAC + flux("M200 2 L200 214", SANG_FONCE, " lent"))
    s += g("2", texte(320, 200, "anévrisme sous", taille=10, couleur="#b71c1c") + texte(320, 212, "les artères rénales", taille=10, couleur="#b71c1c")
           + texte(200, 294, "la paroi s'amincit et la poche grossit", taille=10))
    s += g("3", f'<rect x="187" y="96" width="26" height="118" fill="{PROTH_CLAIR}" stroke="{PROTH}" stroke-width="2.5"/>'
           + "".join(f'<line x1="187" y1="{y}" x2="213" y2="{y}" stroke="#90a4ae"/>' for y in range(102, 212, 7))
           + flux("M200 2 L200 214") + texte(316, 160, "1re solution :", taille=10, couleur=PROTH) + texte(316, 172, "prothèse vasculaire", taille=10, couleur=PROTH)
           + texte(316, 184, "à la place de la poche", taille=10, couleur=PROTH))
    s += g("4", chemin("M268 300 Q230 250 202 214 L200 80", "#212121", 2.5, ' pathLength="1" class="trace"')
           + texte(200, 294, "2e solution : endoprothèse amenée par l'artère, depuis l'aine", taille=10, couleur=METAL))
    endo = (f'<path d="M190 92 L210 92 L210 176 Q226 200 254 260 L240 266 Q218 214 202 192 Q186 214 164 266 L150 260 Q176 200 190 176 Z" '
            f'fill="#eceff1" stroke="{METAL}" stroke-width="2"/>'
            + "".join(chemin(f"M190 {y} L210 {y+8}", METAL, 1) for y in range(96, 172, 10)))
    s += g("5", SAC.replace("#e57373", "#bdbdbd").replace("#b71c1c", "#757575") + '<g class="gonfle">' + endo + "</g>"
           + flux("M200 2 L200 180") + texte(316, 196, "poche exclue", taille=10, couleur="#616161")
           + texte(200, 294, "endoprothèse en Y déployée : le sang passe dedans", taille=10, couleur=METAL))
    return svg(s, "Anévrisme de l'aorte abdominale")


# ---------- membre inférieur droit (vue de face : face interne à droite de l'écran)
JAMBE = ("M140 6 L262 6 C262 40 258 80 252 112 C248 130 244 142 240 156 C236 170 236 178 238 190 "
         "C244 214 236 238 226 256 L226 272 C232 280 238 288 236 296 L170 296 C168 288 170 280 176 272 "
         "L178 256 C168 236 162 214 166 190 C168 178 166 168 162 156 C156 136 150 112 146 86 C142 60 140 30 140 6 Z")
ROTULE = '<ellipse cx="203" cy="162" rx="15" ry="13" fill="#ead0bd" stroke="#c9a588" stroke-width="1.2"/>'
LIGAMENT_INGUINAL = chemin("M144 30 L248 16", "#c9a588", 2, ' stroke-dasharray="5 3"')
A_ILIAQUE_EXT = "M244 0 L232 26"
A_FEM_COMMUNE = "M232 26 L226 54"
A_FEM_PROFONDE = "M226 54 C210 70 196 100 190 136"
A_FEM_SUP_1 = "M226 54 C230 80 232 98 230 112"
A_FEM_SUP_2 = "M230 112 C228 128 224 140 216 152"
A_POPLITEE = "M216 152 L208 182"
A_TIB_ANT = "M208 182 C194 196 190 228 192 254 L196 290"
A_TRONC_TP = "M208 182 L211 196"
A_TIB_POST = "M211 196 C220 222 222 246 218 264 L228 288"
A_FIBULAIRE = "M211 196 C206 222 204 242 204 256"
V_SAPHENE = "M226 292 C232 268 236 240 240 212 C244 186 246 160 248 120 C250 90 246 60 232 40"
DISTAL = [A_POPLITEE, A_TIB_ANT, A_TRONC_TP, A_TIB_POST, A_FIBULAIRE]


def jambe():
    s = f'<path d="{JAMBE}" fill="{PEAU}" stroke="{PEAU_TRAIT}" stroke-width="2"/>' + ROTULE + LIGAMENT_INGUINAL
    s += chemin(A_ILIAQUE_EXT, SANG, 8) + chemin(A_FEM_COMMUNE, SANG, 7.5) + chemin(A_FEM_PROFONDE, SANG, 5)
    s += chemin(A_FEM_SUP_1, SANG, 6) + chemin(A_FEM_SUP_2, SANG, 6) + chemin(A_POPLITEE, SANG, 5.5, ' stroke-dasharray="7 3"')
    s += chemin(A_TIB_ANT, SANG, 3.5) + chemin(A_TRONC_TP, SANG, 4.5) + chemin(A_TIB_POST, SANG, 3.5) + chemin(A_FIBULAIRE, SANG, 3)
    return s


def flux_jambe(proximal=True, femorale_sup=True, distal=True):
    d = []
    if proximal:
        d += [A_ILIAQUE_EXT, A_FEM_COMMUNE, A_FEM_PROFONDE]
    if femorale_sup:
        d += [A_FEM_SUP_1, A_FEM_SUP_2]
    if distal:
        d += DISTAL
    return "".join(flux(x) for x in d)


def gris_distal(liste):
    return "".join(chemin(x, "#9e9e9e", 6, ' opacity=".8"') for x in liste)


def noms_jambe_gauche(etapes=""):
    """Noms placés à gauche de la jambe : visibles à toutes les étapes."""
    return noms(etapes, nom(132, 20, "ligament|inguinal", (160, 27), "end"),
                nom(132, 98, "artère fémorale|profonde", (196, 104), "end"),
                nom(132, 158, "rotule (genou)", (190, 160), "end"),
                nom(132, 232, "artère tibiale|antérieure", (192, 236), "end"),
                nom(132, 286, "pied", (176, 284), "end"))


def legendes_arteres():
    """Noms placés à droite de la jambe : à l'étape 1, quand aucune autre étiquette n'est à droite."""
    return noms("1", nom(284, 10, "artère iliaque externe", (240, 10)),
                nom(284, 32, "artère fémorale commune", (230, 40)),
                nom(284, 98, "artère fémorale|superficielle", (231, 104)),
                nom(284, 166, "artère poplitée|(derrière le genou)", (213, 166)),
                nom(284, 200, "tronc tibio-fibulaire", (210, 190)),
                nom(284, 222, "artère fibulaire", (205, 236)),
                nom(284, 250, "artère tibiale|postérieure", (221, 250)))


def pontage_femoral():
    s = jambe() + noms_jambe_gauche() + legendes_arteres()
    s += g("1", flux_jambe())
    occlusion = f'<rect x="223" y="64" width="14" height="70" rx="6" fill="{PLAQUE}" stroke="{PLAQUE_TRAIT}"/>'
    s += g("2-4", occlusion)
    s += g("2-3", flux_jambe(femorale_sup=False, distal=False) + gris_distal(DISTAL))
    s += g("2", texte(284, 96, "artère fémorale", "start", 10, ROUGE) + texte(284, 108, "superficielle bouchée", "start", 10, ROUGE)
           + texte(90, 270, "la jambe reçoit peu de sang", taille=10))
    s += g("3", chemin(V_SAPHENE, GREFFON, 4, ' opacity=".9"') + texte(296, 240, "(ou prothèse)", "start", 9, GREFFON))
    s += noms("3", nom(296, 214, "veine grande|saphène", (240, 212), couleur=GREFFON, taille=10))
    pont = "M228 44 C268 70 268 140 214 160"
    s += g("3-4", chemin(pont, GREFFON, 6, ' pathLength="1" class="trace"'))
    s += g("3", texte(96, 60, "pont de l'artère fémorale", taille=10, couleur=GREFFON) + texte(96, 72, "commune à l'artère poplitée", taille=10, couleur=GREFFON))
    s += g("4", flux_jambe(femorale_sup=False) + flux(pont) + texte(90, 270, "le sang arrive de nouveau à la jambe", taille=10, couleur=VERT))
    return svg(s, "Pontage fémoro-poplité")


def pontage_arteriel_mi():
    s = jambe() + noms_jambe_gauche() + legendes_arteres()
    s += g("1", flux_jambe())
    occl = f'<rect x="204" y="150" width="14" height="44" rx="6" fill="{PLAQUE}" stroke="{PLAQUE_TRAIT}" transform="rotate(14 211 172)"/>'
    s += g("2-4", occl)
    s += g("2-3", flux_jambe(distal=False) + gris_distal([A_TIB_ANT, A_TIB_POST, A_FIBULAIRE]))
    s += g("2", texte(286, 160, "exemple : artère", "start", 10, ROUGE) + texte(286, 172, "poplitée bouchée", "start", 10, ROUGE))
    pont = "M232 100 C272 150 260 220 220 252"
    s += g("3-4", chemin(pont, GREFFON, 5, ' pathLength="1" class="trace"'))
    s += g("3", texte(292, 200, "dérivation entre", "start", 10, GREFFON) + texte(292, 212, "deux segments", "start", 10, GREFFON)
           + texte(292, 224, "d'artère saine", "start", 10, GREFFON))
    s += g("4", flux_jambe(distal=False) + flux(pont) + flux("M220 252 L218 264 L228 288") + texte(320, 284, "le pied est de nouveau irrigué", taille=10, couleur=VERT))
    return svg(s, "Pontage artériel du membre inférieur")


def amputation():
    pied_necrose = ('<path d="M176 272 L178 256 L226 256 L226 272 C232 280 238 288 236 296 L170 296 C168 288 170 280 176 272 Z" '
                    f'fill="{NECROSE}" opacity=".8" class="signal"/>')
    s = g("1-3", jambe()) + noms_jambe_gauche("1-3") + legendes_arteres()
    s += g("1", flux_jambe() + texte(330, 140, "circulation normale", taille=10))
    s += g("2-3", f'<rect x="223" y="64" width="14" height="70" rx="6" fill="{PLAQUE}" stroke="{PLAQUE_TRAIT}"/>'
           + flux_jambe(femorale_sup=False, distal=False) + gris_distal(DISTAL) + pied_necrose)
    s += g("2", texte(310, 280, "tissus non viables", taille=10, couleur=NECROSE) + texte(310, 292, "(gangrène)", taille=10, couleur=NECROSE))
    s += g("3", chemin("M150 222 L256 222", ROUGE, 2.5, ' stroke-dasharray="6 5"') + texte(320, 218, "niveau de coupe", taille=10, couleur=ROUGE)
           + texte(320, 230, "exemple : sous le genou", taille=9, couleur=ROUGE))
    moignon = ("M140 6 L262 6 C262 40 258 80 252 112 C248 130 244 142 240 156 C236 170 236 178 238 190 "
               "C242 206 240 218 234 226 C218 240 186 240 170 226 C164 218 164 206 166 190 C168 178 166 168 162 156 "
               "C156 136 150 112 146 86 C142 60 140 30 140 6 Z")
    s += g("4", f'<path d="{moignon}" fill="{PEAU}" stroke="{PEAU_TRAIT}" stroke-width="2"/>' + ROTULE + LIGAMENT_INGUINAL
           + chemin(A_ILIAQUE_EXT, SANG, 8) + chemin(A_FEM_COMMUNE, SANG, 7.5) + chemin(A_FEM_PROFONDE, SANG, 5)
           + chemin("M170 228 Q202 246 234 228", "#263238", 1.5, ' stroke-dasharray="3 3"')
           + texte(310, 250, "moignon refermé", taille=10) + texte(310, 262, "par la peau et le muscle", taille=10))
    return svg(s, "Amputation")


# ================================================================== THORAX
P_DROIT = ("M184 64 C176 40 150 30 126 40 C100 52 86 92 78 134 C70 176 66 222 64 262 "
           "C96 244 140 240 186 262 L188 120 Z")
P_GAUCHE = ("M216 64 C224 40 250 30 274 40 C300 52 316 92 324 134 C332 176 336 224 338 268 "
            "C304 254 270 254 246 268 L246 232 C226 226 218 206 222 184 L214 120 Z")
SCISSURE_HORIZ = "M180 146 Q130 140 76 140"
SCISSURE_OBL_D = "M90 112 Q106 124 120 140 C142 176 162 222 184 258"
SCISSURE_OBL_G = "M310 96 C290 146 266 206 246 266"
LOBES = {
    "LSD": "M20 0 L210 0 L210 146 L180 146 Q130 140 120 140 Q106 124 90 112 L20 110 Z",
    "LMD": "M210 146 L180 146 Q130 140 120 140 C142 176 162 222 184 258 L210 270 Z",
    "LID": "M20 110 L90 112 Q106 124 120 140 C142 176 162 222 184 258 L184 300 L20 300 Z",
    "LSG": "M200 0 L380 0 L380 92 L310 96 C290 146 266 206 246 266 L200 290 Z",
    "LIG": "M380 92 L310 96 C290 146 266 206 246 266 L246 300 L380 300 Z",
}
TRACHEE = "M200 0 L200 86"
BRONCHES = [("M200 86 L178 112", 12), ("M200 86 L232 116", 10), ("M190 98 L158 86", 6), ("M178 112 L172 140", 8),
            ("M174 130 L160 156", 5), ("M172 140 L166 178", 6), ("M222 108 L248 94", 6), ("M232 116 L244 160", 6),
            ("M158 86 L140 70", 3), ("M160 156 L146 176", 3), ("M166 178 L150 214", 3), ("M248 94 L270 72", 3), ("M244 160 L262 200", 3)]


def thorax(lobes_visibles=None, id_clip="t", trachee=True):
    """Poumons de face : lobes, scissures, trachée, bronches, cœur entre les deux, diaphragme."""
    lobes_visibles = lobes_visibles or {}
    s = f'<defs><clipPath id="{id_clip}D"><path d="{P_DROIT}"/></clipPath><clipPath id="{id_clip}G"><path d="{P_GAUCHE}"/></clipPath></defs>'
    s += '<path d="M182 176 C150 196 158 272 210 276 C268 278 268 212 236 186 Z" fill="#efc3bb" stroke="#c98e85" stroke-width="1.2"/>'
    s += '<path d="M54 270 Q108 232 196 262 Q214 268 232 266 Q290 246 350 276" fill="none" stroke="#b0937c" stroke-width="3"/>'
    for nom, d in LOBES.items():
        clip = f"{id_clip}D" if nom.endswith("D") else f"{id_clip}G"
        s += g(lobes_visibles.get(nom, ""), f'<path d="{d}" clip-path="url(#{clip})" fill="{POUMON}"/>')
    s += f'<path d="{P_DROIT}" fill="none" stroke="{POUMON_TRAIT}" stroke-width="2"/><path d="{P_GAUCHE}" fill="none" stroke="{POUMON_TRAIT}" stroke-width="2"/>'
    for d in (SCISSURE_HORIZ, SCISSURE_OBL_D, SCISSURE_OBL_G):
        s += chemin(d, POUMON_TRAIT, 1.8)
    if trachee:
        s += chemin(TRACHEE, BRONCHE_TRAIT, 20) + chemin(TRACHEE, BRONCHE, 16)
        s += "".join(f'<line x1="192" y1="{y}" x2="208" y2="{y}" stroke="{BRONCHE_TRAIT}" stroke-width="1.2"/>' for y in range(8, 84, 8))
        for d, l in BRONCHES:
            s += chemin(d, BRONCHE_TRAIT, l + 2) + chemin(d, BRONCHE, l)
    return s


def etiquettes_lobes(taille=9):
    return ""


def noms_thorax(droit="", sd="", md="", idr="", sg="", ig=""):
    """Noms du thorax. Chaque paramètre = étapes où le lobe (ou le poumon droit) est encore là."""
    c = "#7b3b35"
    return (noms("", nom(216, 12, "trachée", (206, 20)), nom(340, 16, "poumon gauche", ancre="middle", taille=9.5),
                 nom(396, 84, "bronche souche|gauche", (230, 112), "end"),
                 nom(396, 124, "grande|scissure", (300, 122), "end"),
                 nom(214, 238, "cœur", ancre="middle", taille=9),
                 nom(40, 282, "diaphragme", (60, 266), "middle"))
            + noms(droit, nom(62, 16, "poumon droit", ancre="middle", taille=9.5),
                   nom(2, 60, "bronche souche|droite", (186, 102)),
                   nom(56, 98, "grande|scissure", (94, 116), "end"),
                   nom(56, 136, "petite|scissure", (80, 140), "end"))
            + noms(sd, nom(124, 82, "lobe|supérieur", ancre="middle", couleur=c))
            + noms(md, nom(150, 196, "lobe|moyen", ancre="middle", couleur=c))
            + noms(idr, nom(98, 200, "lobe|inférieur", ancre="middle", couleur=c))
            + noms(sg, nom(284, 132, "lobe|supérieur", ancre="middle", couleur=c))
            + noms(ig, nom(296, 246, "lobe|inférieur", ancre="middle", couleur=c)))


def lobectomie():
    s = thorax(lobes_visibles={"LID": "1-3"}, id_clip="lo") + noms_thorax(idr="1-3")
    s += g("1", etiquettes_lobes() + texte(120, 294, "poumon droit : 3 lobes", taille=10) + texte(290, 294, "poumon gauche : 2 lobes", taille=10))
    s += g("2-3", f'<circle cx="112" cy="236" r="12" fill="{LESION}" class="pulse"/>')
    s += g("2", texte(120, 294, "lobe inférieur droit atteint", taille=10, couleur=LESION))
    s += g("3", f'<path d="{LOBES["LID"]}" clip-path="url(#loD)" fill="#ef9a9a" stroke="{ROUGE}" stroke-width="3" stroke-dasharray="6 4" class="signal"/>'
           + chemin("M172 140 L166 178", ROUGE, 3) + texte(120, 294, "le lobe et sa bronche sont retirés", taille=10, couleur=ROUGE))
    s += g("4", texte(120, 294, "les lobes supérieur et moyen restent", taille=10, couleur=VERT))
    return svg(s, "Lobectomie")


def segmentectomie():
    s = thorax(id_clip="se") + noms_thorax()
    seg = "M226 70 C238 46 262 38 282 46 L290 66 L240 92 Z"
    s += g("1", etiquettes_lobes() + texte(290, 294, "chaque lobe est fait de segments", taille=10))
    s += g("1-3", f'<path d="{seg}" clip-path="url(#seG)" fill="#f8d0cb" stroke="{POUMON_TRAIT}" stroke-width="1.5" stroke-dasharray="3 3"/>')
    s += g("2-3", f'<circle cx="258" cy="62" r="8" fill="{LESION}" class="pulse"/>')
    s += g("2", texte(290, 294, "lésion dans un seul segment", taille=10, couleur=LESION))
    s += g("3", f'<path d="{seg}" clip-path="url(#seG)" fill="none" stroke="{ROUGE}" stroke-width="3"/>' + texte(290, 294, "seul ce segment est retiré", taille=10, couleur=ROUGE))
    s += g("4", f'<path d="{seg}" clip-path="url(#seG)" fill="#fff" stroke="#bdbdbd" stroke-dasharray="4 4"/>' + texte(290, 294, "le reste du poumon est préservé", taille=10, couleur=VERT))
    return svg(s, "Segmentectomie")


def pneumectomie():
    s = thorax(lobes_visibles={"LSD": "1-3", "LMD": "1-3", "LID": "1-3"}, id_clip="pn") + noms_thorax("1-3", "1-3", "1-3", "1-3")
    s += g("1", etiquettes_lobes())
    s += g("2-3", f'<circle cx="150" cy="124" r="20" fill="{LESION}" class="pulse"/>')
    s += g("2", texte(120, 294, "tumeur étendue au poumon droit", taille=10, couleur=LESION))
    s += g("3", f'<path d="{P_DROIT}" fill="none" stroke="{ROUGE}" stroke-width="3" stroke-dasharray="6 4"/>' + texte(120, 294, "tout le poumon est retiré", taille=10, couleur=ROUGE))
    s += g("4", f'<path d="{P_DROIT}" fill="#fafafa" stroke="#bdbdbd" stroke-dasharray="5 5"/>'
           + texte(124, 180, "cavité vide", taille=10, couleur="#9e9e9e")
           + f'<path d="M200 86 L188 100" stroke="{BRONCHE_TRAIT}" stroke-width="12" stroke-linecap="round"/>'
           + texte(130, 112, "bronche suturée", taille=9, couleur="#5f7a96")
           + texte(290, 294, "un seul poumon reste", taille=10, couleur=VERT))
    return svg(s, "Pneumectomie")


def wedge():
    s = thorax(id_clip="we") + noms_thorax()
    coin = "M340 190 L300 206 L340 226 Z"
    s += g("1", etiquettes_lobes())
    s += g("2-3", f'<circle cx="324" cy="206" r="7" fill="{LESION}" class="pulse"/>')
    s += g("2", texte(280, 294, "petite lésion en périphérie", taille=10, couleur=LESION))
    s += g("3", f'<path d="{coin}" clip-path="url(#weG)" fill="none" stroke="{ROUGE}" stroke-width="3"/>' + texte(280, 294, "découpe en forme de coin", taille=10, couleur=ROUGE))
    s += g("4", f'<path d="{coin}" clip-path="url(#weG)" fill="#fff" stroke="#bdbdbd" stroke-dasharray="4 4"/>'
           + texte(280, 294, "seul le coin est retiré", taille=10, couleur=VERT))
    return svg(s, "Résection en coin (wedge)")


def mediastinoscopie():
    s = '<g transform="translate(12 34) scale(.92)" opacity=".55">' + thorax(id_clip="me", trachee=False) + "</g>"
    s += f'<path d="M150 0 L150 26 Q200 42 250 26 L250 0" fill="{PEAU}" stroke="{PEAU_TRAIT}" stroke-width="2"/>'
    s += noms("", nom(290, 14, "cou", taille=10, couleur="#8d6e63"),
              nom(160, 44, "trachée", (190, 44), "end"),
              nom(150, 152, "bronche souche|droite", (176, 136), "end"),
              nom(244, 156, "bronche souche|gauche", (222, 138)),
              nom(80, 262, "poumon|droit", ancre="middle"), nom(318, 262, "poumon|gauche", ancre="middle"),
              nom(150, 70, "ganglions|lymphatiques", (172, 64), "end"))
    s += chemin("M196 30 L196 114", BRONCHE_TRAIT, 20) + chemin("M196 30 L196 114", BRONCHE, 16)
    s += "".join(f'<line x1="188" y1="{y}" x2="204" y2="{y}" stroke="{BRONCHE_TRAIT}" stroke-width="1.2"/>' for y in range(36, 112, 8))
    s += chemin("M196 114 L174 138", BRONCHE_TRAIT, 12) + chemin("M196 114 L226 140", BRONCHE_TRAIT, 10)
    s += chemin("M196 114 L174 138", BRONCHE, 9) + chemin("M196 114 L226 140", BRONCHE, 7)
    gangl = [(178, 62), (178, 86), (214, 70), (214, 96), (196, 132)]
    s += "".join(f'<ellipse cx="{x}" cy="{y}" rx="7" ry="5" fill="#a5d6a7" stroke="{VERT}"/>' for x, y in gangl)
    s += g("1", texte(232, 78, "médiastin : autour", "start", 10, VERT) + texte(232, 90, "de la trachée", "start", 10, VERT)
           + texte(196, 294, "le médiastin : espace entre les deux poumons", taille=10))
    s += g("2-5", chemin("M184 18 L208 18", ROUGE, 3))
    s += g("2", texte(232, 40, "petite incision au-dessus", "start", 10, ROUGE) + texte(232, 52, "du sternum", "start", 10, ROUGE))
    s += g("3-4", chemin("M200 8 L204 100", METAL, 8, ' pathLength="1" class="trace"'))
    s += g("3", texte(232, 110, "endoscope le long", "start", 10, METAL) + texte(232, 122, "de la trachée", "start", 10, METAL))
    s += g("4", cercle_signal(214, 96, 11) + texte(232, 110, "prélèvement", "start", 10, ROUGE))
    s += g("5", '<circle cx="330" cy="210" r="34" fill="#f1f8e9" stroke="#7cb342" stroke-width="2"/>'
           f'<ellipse cx="330" cy="210" rx="12" ry="8" fill="#a5d6a7" stroke="{VERT}"/>' + texte(330, 262, "analyse du ganglion", taille=10, couleur="#33691e"))
    return svg(s, "Médiastinoscopie")


def talcage():
    s = ""
    for y in range(30, 260, 34):
        s += f'<ellipse cx="{44 + abs(140 - y) / 12:.1f}" cy="{y}" rx="9" ry="13" fill="#eee5dc" stroke="#a1887f" stroke-width="1.5"/>'
    s += '<path d="M60 22 Q34 150 62 282" fill="none" stroke="#e0bfae" stroke-width="10"/>'
    s += '<path d="M260 20 L260 280" stroke="#eeeeee" stroke-width="30"/>' 
    cavite = "M68 28 Q44 150 70 276 Q150 252 244 272 L244 28 Z"
    s += f'<path d="{cavite}" fill="#e3f2fd" stroke="#1e88e5" stroke-width="2.5"/>'
    s += '<path d="M56 286 Q150 250 252 282" fill="none" stroke="#b0937c" stroke-width="5"/>'
    s += noms("", nom(150, 297, "diaphragme", ancre="middle", taille=9, couleur="#8d6e63"),
              nom(18, 14, "côtes", (40, 30), couleur="#8d6e63"),
              nom(4, 296, "muscles intercostaux", (52, 268), couleur="#8d6e63"),
              nom(260, 290, "médiastin", ancre="middle", taille=9, couleur="#757575"),
              nom(290, 40, "plèvre pariétale", (246, 50), taille=10, couleur="#1565c0"),
              nom(290, 120, "plèvre viscérale", (240, 112), taille=10, couleur="#7b1fa2"))
    s += noms("2-3", nom(156, 52, "cavité pleurale", ancre="middle", couleur="#1565c0"))
    poumon_plein = "M74 34 Q52 150 76 270 Q150 248 240 266 L240 34 Z"
    poumon_retracte = "M120 70 Q104 150 122 232 Q170 222 238 236 L238 70 Z"
    s += g("1", f'<path d="{poumon_plein}" fill="{POUMON}" stroke="#7b1fa2" stroke-width="2.5"/>' + texte(160, 160, "poumon")
           + texte(330, 160, "les 2 feuillets", taille=10) + texte(330, 172, "glissent l'un sur l'autre", taille=10))
    s += g("2-3", f'<path d="{poumon_retracte}" fill="{POUMON}" stroke="#7b1fa2" stroke-width="2.5"/>' + texte(180, 160, "poumon"))
    s += g("2", texte(90, 150, "air", taille=10, couleur="#1565c0") + texte(330, 150, "air ou liquide entre", taille=10, couleur="#1565c0")
           + texte(330, 162, "les 2 feuillets :", taille=10, couleur="#1565c0") + texte(330, 174, "le poumon se rétracte", taille=10, couleur="#1565c0"))
    s += g("3", chemin("M0 168 L96 160", METAL, 6, ' pathLength="1" class="trace"')
           + "".join(f'<circle cx="{x}" cy="{y}" r="3" fill="#fff" stroke="#9e9e9e"/>' for x, y in
                     [(80, 60), (70, 110), (98, 140), (72, 196), (86, 240), (130, 54), (170, 250), (214, 50), (108, 258), (64, 150)])
           + texte(330, 150, "talc injecté", taille=10, couleur=METAL) + texte(330, 162, "entre les 2 feuillets", taille=10, couleur=METAL))
    s += g("4-5", f'<path d="{poumon_plein}" fill="{POUMON}" stroke="#5d4037" stroke-width="5"/>' + texte(160, 160, "poumon"))
    s += g("4", texte(330, 150, "les 2 feuillets", taille=10, couleur="#5d4037") + texte(330, 162, "collent entre eux", taille=10, couleur="#5d4037"))
    s += g("5", texte(330, 150, "l'air ou le liquide", taille=10, couleur=VERT) + texte(330, 162, "ne peut plus revenir", taille=10, couleur=VERT))
    return svg(s, "Talcage ou pleurodèse")


DESSINS = {
    "anatomie-coeur": anatomie_coeur,
    "pontage-coronarien": pontage_coronarien, "coronarographie": coronarographie,
    "remplacement-valve-aortique": remplacement_valve_aortique, "ross": ross, "bentall": bentall,
    "tirone-david": tirone_david, "endocardite": endocardite, "greffe-cardiaque": greffe_cardiaque,
    "heartmate": heartmate,
    "anevrisme-aorte": anevrisme, "pontage-arteriel-mi": pontage_arteriel_mi, "amputation": amputation,
    "endarteriectomie": endarteriectomie, "angioplastie-stent": angioplastie, "pontage-femoral": pontage_femoral,
    "fogarty": fogarty,
    "lobectomie": lobectomie, "segmentectomie": segmentectomie, "pneumectomie": pneumectomie,
    "wedge": wedge, "mediastinoscopie": mediastinoscopie, "talcage": talcage,
}

if __name__ == "__main__":
    os.makedirs(SORTIE, exist_ok=True)
    for cle, fonction in DESSINS.items():
        with open(os.path.join(SORTIE, cle + ".svg"), "w", encoding="utf-8") as f:
            f.write(fonction())
    print(len(DESSINS), "animations générées dans", SORTIE)
