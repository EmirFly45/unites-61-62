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
# Repère commun aux deux vues (coupe et face), 400 x 300.
CONTOUR = ("M92 108 C70 138 70 190 98 226 C136 268 196 298 252 298 C298 296 326 262 324 216 "
           "C322 176 314 140 304 110 C292 86 258 80 232 86 L172 90 C142 86 108 90 92 108 Z")
OD = "M100 116 C92 138 94 164 110 182 L116 188 L164 188 L170 180 C176 158 174 124 162 106 C142 98 114 102 100 116 Z"
VD = "M112 194 L116 188 L164 188 L184 192 C198 220 216 250 234 274 C196 272 150 252 120 226 C106 212 104 200 112 194 Z"
OG = "M222 100 C250 92 286 96 298 118 C302 136 294 150 284 158 L280 166 L228 166 L222 156 C214 140 214 116 222 100 Z"
VG = ("M194 172 L228 166 L280 166 L286 172 C304 192 308 226 298 254 C288 274 270 284 256 284 "
      "C240 262 222 228 206 196 L194 182 Z")
VG_DILATE = ("M190 170 L226 162 L284 162 L292 170 C316 194 320 232 306 262 C294 284 272 292 254 290 "
             "C236 266 214 228 198 198 L190 182 Z")
AORTE = "M210 186 C206 160 194 132 192 96 C190 46 222 30 252 30 C282 30 300 44 300 76"
TRONC_AP = "M178 198 C182 176 196 160 214 146 L230 112 L240 94"
AP_GAUCHE = "M240 94 Q272 88 306 84"
AP_DROITE = "M232 98 Q180 84 124 78"
VCS = "M114 14 L114 118"
VCI = "M106 300 L108 172"
VP_HAUT = "M354 108 L294 112"
VP_BAS = "M354 142 L290 142"
BRANCHES_CROSSE = "M226 34 L222 8 M250 30 L250 6 M274 34 L280 10"
AORTE_DESC = "M300 70 L300 300"
# Artères coronaires (vue de face)
# Coronaire droite : naît du sinus droit, descend dans le sillon auriculo-ventriculaire droit jusqu'au bord droit (marge aiguë)
CD = "M200 152 C190 164 172 178 150 192 C128 206 110 220 102 238 C98 250 102 262 112 270"
CD_POST = "M112 270 C128 284 150 294 176 300"          # suite sur la face inférieure (en pointillé)
CONUS = "M196 160 C204 170 212 180 222 188"           # branche du conus (infundibulum)
MARG_D = "M106 236 C130 248 158 262 194 274"          # branche marginale droite
# Tronc commun : naît du sinus gauche, passe derrière le tronc pulmonaire puis se divise
TC = "M222 160 L240 172"
IVA = "M240 172 C244 190 247 208 247 228 C247 252 251 274 260 294"
IVA_POINTE = "M260 294 C266 300 274 298 278 290"     # l'IVA contourne la pointe (pointillé)
CX = "M240 172 C258 166 278 166 296 172 C310 178 318 188 322 200"
CX_POST = "M322 200 C324 214 322 228 318 240"         # suite sur la face postérieure (pointillé)
MARGINALE = "M314 184 C318 206 314 230 304 252"      # branche marginale (du bord gauche)
DIAG = "M245 198 C262 208 280 222 292 242"
DIAG2 = "M247 236 C262 246 274 260 282 276"
SEPTALES = "M246 210 L238 216 M247 228 L239 233 M248 248 L241 252"
FLUX_GAUCHE = "M222 160 L240 172 C244 190 247 208 247 228 C247 252 251 274 260 294"
# Territoires vascularisés (vue de face)
TERR_IVA = ("M240 172 C226 196 214 236 214 270 C222 284 240 294 262 298 C280 296 296 286 300 268 "
            "C296 240 284 212 270 190 C260 178 250 172 240 172 Z")
TERR_CX = "M296 172 C312 180 324 200 328 224 C330 250 320 274 302 284 C300 252 292 220 278 190 C284 180 290 174 296 172 Z"
TERR_CD = "M200 152 C176 176 132 200 108 226 C100 246 104 264 120 276 C150 292 186 298 214 298 C212 262 214 226 226 196 C214 180 206 164 200 152 Z"
# Positions des valves (coupe)
P_TRICUSPIDE = (140, 192); P_PULMONAIRE = (191, 169); P_MITRALE = (254, 168); P_AORTIQUE = (210, 188)


def valves_coupe():
    s = ""
    # tricuspide (OD -> VD) et mitrale (OG -> VG) : feuillets, cordages, piliers
    for d in ("M116 188 Q126 200 136 206", "M164 188 Q154 200 144 206",
              "M228 166 Q238 180 248 188", "M280 166 Q270 180 260 188"):
        s += chemin(d, VALVE_TRAIT, 4) + chemin(d, VALVE, 2)
    for d in ("M136 206 L130 226", "M144 206 L152 226", "M248 188 L244 222", "M260 188 L268 222"):
        s += chemin(d, "#efe6d6", 1)
    s += '<ellipse cx="130" cy="230" rx="5" ry="7" fill="#c87466"/><ellipse cx="152" cy="230" rx="5" ry="7" fill="#c87466"/>'
    s += '<ellipse cx="244" cy="226" rx="6" ry="8" fill="#c87466"/><ellipse cx="268" cy="226" rx="6" ry="8" fill="#c87466"/>'
    return s


def valves_sigmoides():
    """Valve aortique (base de l'aorte) et valve pulmonaire (base de l'artère pulmonaire)."""
    s = ""
    for d in ("M199 186 Q204 194 209 192", "M221 186 Q216 194 211 192",
              "M183 161 Q184 170 190 170", "M199 177 Q190 176 191 170"):
        s += chemin(d, VALVE_TRAIT, 3.5) + chemin(d, VALVE, 1.6)
    return s


def coeur_coupe(cavite_vg=VG, pale=False, battement="bat doux", vaisseaux=True):
    """Cœur en coupe frontale : cavités, septum, valves, gros vaisseaux."""
    muscle = MUSCLE_PALE if pale else MUSCLE
    s = ""
    if vaisseaux:
        s += tube(AORTE_DESC, PAROI, SANG_CLAIR, 23) + tube(AP_DROITE, VEINE, VEINE_CLAIR, 14) + tube(VCI, VEINE, VEINE_CLAIR, 26)
    coeur = f'<path d="{CONTOUR}" fill="{muscle}" stroke="{MUSCLE_TRAIT}" stroke-width="2"/>'
    coeur += f'<path d="{OD}" fill="{VEINE_CLAIR}" stroke="{VEINE}" stroke-width="1.4"/>'
    coeur += f'<path d="{VD}" fill="{VEINE_CLAIR}" stroke="{VEINE}" stroke-width="1.4"/>'
    coeur += f'<path d="{OG}" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="1.4"/>'
    coeur += f'<path d="{cavite_vg}" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="1.4"/>'
    coeur += valves_coupe()
    s += g("", coeur, f' class="{battement}"' if battement else "")
    if vaisseaux:
        s += tube(VP_HAUT, PAROI, SANG_CLAIR, 13) + tube(VP_BAS, PAROI, SANG_CLAIR, 13)
        s += tube(VCS, VEINE, VEINE_CLAIR, 26)
        s += chemin(BRANCHES_CROSSE, PAROI, 9) + chemin(BRANCHES_CROSSE, SANG_CLAIR, 4)
        s += tube(AORTE, PAROI, SANG_CLAIR, 25)
        s += tube(TRONC_AP, VEINE, VEINE_CLAIR, 23) + tube(AP_GAUCHE, VEINE, VEINE_CLAIR, 14)
        s += valves_sigmoides()
    return s


def noms_cavites_coupe():
    return (nom(136, 140, "oreillette|droite", ancre="middle", couleur=VEINE_FONCE)
            + nom(174, 244, "ventricule|droit", ancre="middle", couleur=VEINE_FONCE)
            + nom(256, 126, "oreillette|gauche", ancre="middle", couleur=SANG_FONCE)
            + nom(262, 252, "ventricule|gauche", ancre="middle", couleur=SANG_FONCE))


def noms_vaisseaux_haut():
    """Gros vaisseaux, communs à la coupe et à la vue de face."""
    return (nom(98, 24, "veine cave|supérieure", (114, 30), "end")
            + nom(98, 60, "artère pulmonaire|droite", (150, 82), "end")
            + nom(90, 256, "veine cave|inférieure", (107, 282), "end")
            + nom(396, 14, "crosse de l'aorte", (282, 34), "end")
            + nom(396, 38, "tronc pulmonaire", (228, 118), "end")
            + nom(396, 60, "artère pulmonaire|gauche", (300, 86), "end")
            + nom(396, 92, "aorte descendante", (300, 98), "end"))


def noms_coupe():
    return (noms_cavites_coupe() + noms_vaisseaux_haut()
            + nom(80, 112, "valve|aortique", P_AORTIQUE, "end")
            + nom(66, 148, "valve|pulmonaire", P_PULMONAIRE, "end")
            + nom(66, 188, "valve|tricuspide", (140, 198), "end")
            + nom(2, 226, "septum|interventriculaire", (219, 236))
            + nom(396, 124, "veines|pulmonaires", (338, 114), "end")
            + nom(396, 196, "valve|mitrale", (256, 174), "end")
            + nom(396, 222, "cordages", (264, 206), "end")
            + nom(396, 244, "muscles|papillaires", (270, 226), "end")
            + nom(396, 272, "myocarde|(paroi du cœur)", (310, 252), "end"))


def noms_face():
    return (noms_vaisseaux_haut()
            + nom(126, 148, "oreillette|droite", ancre="middle", couleur="#5d4037")
            + nom(176, 246, "ventricule|droit", ancre="middle", couleur="#5d4037")
            + nom(296, 226, "ventricule|gauche", ancre="middle", couleur="#5d4037")
            + nom(66, 100, "auricule|droite", (170, 104), "end")
            + nom(396, 124, "auricule|gauche", (300, 140), "end")
            + nom(396, 164, "veines|pulmonaires", (344, 144), "end")
            + nom(66, 196, "artère|coronaire droite", (146, 194), "end")
            + nom(66, 232, "branche|marginale droite", (150, 260), "end")
            + nom(396, 186, "tronc commun", (232, 166), "end")
            + nom(396, 204, "artère circonflexe", (306, 177), "end")
            + nom(396, 222, "branche marginale", (316, 214), "end")
            + nom(396, 248, "branches diagonales", (286, 232), "end")
            + nom(396, 272, "artère interventriculaire|antérieure (IVA)", (249, 262), "end"))


def etiquettes_cavites(taille=12):
    return (texte(132, 146, "OD", taille=taille, couleur=VEINE_FONCE) + texte(158, 244, "VD", taille=taille, couleur=VEINE_FONCE)
            + texte(258, 136, "OG", taille=taille, couleur=SANG_FONCE) + texte(266, 246, "VG", taille=taille, couleur=SANG_FONCE))


FLUX_CAVES = ["M114 16 L114 150", "M106 298 L108 176"]
FLUX_OD_VD = "M128 160 Q138 190 140 212"
FLUX_VD_AP = "M160 236 Q176 222 178 198 C182 176 196 160 214 146 L230 112 L240 94 Q272 88 306 84"
FLUX_VP_OG = "M354 110 L294 112 Q270 120 262 140"
FLUX_OG_VG = "M262 140 Q256 170 256 212"
FLUX_VG_AO = ("M262 236 Q240 226 222 206 Q212 196 210 186 C206 160 194 132 192 96 C190 46 222 30 252 30 "
              "C282 30 300 44 300 76 L300 100")
FLUX_AORTE = "M196 140 C194 120 192 110 192 96 C190 46 222 30 252 30 C282 30 300 44 300 76 L300 100"


def coronaires_face(couleur=SANG, larg=1.0):
    """Arbre coronaire vu de face (proportions d'après les atlas d'anatomie)."""
    c = chemin(CD, couleur, 4.6 * larg) + chemin(CONUS, couleur, 1.8 * larg) + chemin(MARG_D, couleur, 2.4 * larg)
    c += chemin(CD_POST, couleur, 3.4 * larg, ' stroke-dasharray="5 4" opacity=".7"')
    c += chemin(TC, couleur, 5.6 * larg) + chemin(IVA, couleur, 4.4 * larg) + chemin(IVA_POINTE, couleur, 2.8 * larg, ' stroke-dasharray="4 3" opacity=".7"')
    c += chemin(DIAG, couleur, 2.8 * larg) + chemin(DIAG2, couleur, 2.2 * larg) + chemin(SEPTALES, couleur, 1.4 * larg, ' opacity=".8"')
    c += chemin(CX, couleur, 4 * larg) + chemin(MARGINALE, couleur, 2.6 * larg) + chemin(CX_POST, couleur, 3 * larg, ' stroke-dasharray="5 4" opacity=".7"')
    return c


def coeur_face(pale=False, battement="bat doux", coronaires=True):
    """Cœur vu de face : le ventricule droit forme l'essentiel de la face antérieure, le VG le bord gauche ;
    auricules, sillons graisseux, arbre coronaire avec ses branches."""
    s = chemin(AORTE_DESC, SANG, 23) + chemin(AP_DROITE, VEINE, 14) + chemin(VCI, VEINE, 26)
    muscle = MUSCLE_PALE if pale else "#e39b8d"
    sombre = "#c7a69e" if pale else "#cf7d70"
    c = f'<path d="{CONTOUR}" fill="{muscle}" stroke="{MUSCLE_TRAIT}" stroke-width="2"/>'
    # face antérieure du ventricule droit (plus claire) entre le sillon AV droit et le sillon interventriculaire
    c += (f'<path d="M200 152 C176 176 132 200 108 226 C104 250 112 266 130 278 C168 294 212 300 256 298 '
          f'C250 270 246 240 246 210 C244 192 242 180 236 172 C222 166 210 160 200 152 Z" fill="{"#d9bfb8" if pale else "#eaa99c"}"/>')
    # infundibulum (chambre de chasse du VD) sous le tronc pulmonaire
    c += f'<path d="M184 196 C188 176 200 160 214 150 L232 160 C226 176 222 190 220 204 Z" fill="{"#d9bfb8" if pale else "#eeb3a6"}" opacity=".9"/>'
    # oreillette droite
    c += f'<path d="M92 108 C78 134 80 170 100 196 C118 206 140 200 160 188 C176 176 190 160 196 150 L176 104 C150 92 110 92 92 108 Z" fill="{"#cdb2ab" if pale else "#d98d80"}"/>'
    # auricule droite (repliée sur la racine de l'aorte) et auricule gauche (à côté du tronc pulmonaire)
    c += f'<path d="M156 96 C172 80 196 88 198 104 C196 118 180 124 164 116 C158 110 154 104 156 96 Z" fill="{sombre}" stroke="{MUSCLE_TRAIT}" stroke-width="1.2"/>'
    c += f'<path d="M262 148 C262 130 284 120 302 128 C314 136 310 154 296 160 C282 164 268 160 262 148 Z" fill="{sombre}" stroke="{MUSCLE_TRAIT}" stroke-width="1.2"/>'
    # sillons graisseux où cheminent les coronaires
    for d, l in ((CD, 9), (IVA, 9), (CX, 9), (MARG_D, 5)):
        c += chemin(d, "#f6e3b0", l, ' opacity=".85"')
    if coronaires:
        c += coronaires_face()
    s += g("", c, f' class="{battement}"' if battement else "")
    s += chemin(VP_HAUT, PAROI, 13) + chemin(VP_BAS, PAROI, 13)
    s += chemin(VCS, VEINE, 26) + chemin(BRANCHES_CROSSE, PAROI, 9)
    # aorte ascendante : sa racine est en partie cachée par l'auricule droite et le tronc pulmonaire
    s += chemin("M200 150 C196 128 192 112 192 96 C190 46 222 30 252 30 C282 30 300 44 300 76", SANG, 25)
    s += chemin("M198 150 C196 140 195 132 194 124", SANG_FONCE, 1.2, ' opacity=".4"')
    s += chemin(TRONC_AP, VEINE, 23) + chemin(AP_GAUCHE, VEINE, 14)
    # la coronaire droite et le tronc commun sortent de la racine : redessiner leur origine par-dessus
    if coronaires:
        s += chemin("M198 146 L200 152 C196 156 194 158 192 162", SANG, 4.6)
    return s


def etiquettes_face():
    return noms("", noms_face())


def flux_coronaires():
    return flux(CD) + flux(FLUX_GAUCHE) + flux(CX) + flux(DIAG, "#fff", " lent")


def territoires():
    """Territoires myocardiques irrigués par chaque artère (vue de face)."""
    return (f'<path d="{TERR_CD}" fill="#1e88e5" opacity=".28"/>'
            f'<path d="{TERR_IVA}" fill="#fdd835" opacity=".38"/>'
            f'<path d="{TERR_CX}" fill="#43a047" opacity=".32"/>')


def mini_coeur(x, y, cibles, echelle=0.26):
    """Petit cœur en coupe dans un coin, qui montre où se trouve la valve opérée."""
    marques = "".join(f'<circle cx="{cx}" cy="{cy}" r="22" fill="none" stroke="{ROUGE}" stroke-width="8" class="signal"/>' for cx, cy in cibles)
    return (f'<g transform="translate({x} {y}) scale({echelle})"><rect x="50" y="-4" width="320" height="310" rx="16" fill="#fff" stroke="#b0bec5" stroke-width="4"/>'
            + coeur_coupe(battement="") + etiquettes_cavites(28) + marques + "</g>")


# ------------------------------------------------------------------ fiche anatomie
def anatomie_coeur():
    s = coeur_coupe() + noms("", noms_coupe())
    s += g("1", texte(200, 294, "bleu : sang pauvre en oxygène · rouge : sang riche en oxygène", taille=10))
    s += g("2,8", "".join(flux(d, VEINE_FONCE) for d in FLUX_CAVES))
    s += g("2", cercle_signal(114, 40, 15) + cercle_signal(107, 270, 15))
    s += g("3,8", flux(FLUX_OD_VD, VEINE_FONCE))
    s += g("3", cercle_signal(*P_TRICUSPIDE, 20))
    s += g("4,8", flux(FLUX_VD_AP, VEINE_FONCE))
    s += g("4", cercle_signal(*P_PULMONAIRE, 14) + texte(312, 84, "→ poumons", "start", 9, VEINE_FONCE))
    s += g("5,8", flux(FLUX_VP_OG, SANG_FONCE))
    s += g("5", texte(352, 158, "← des poumons", "middle", 9, SANG_FONCE))
    s += g("6,8", flux(FLUX_OG_VG, SANG_FONCE))
    s += g("6", cercle_signal(*P_MITRALE, 22) + texte(250, 294, "la paroi du VG est la plus épaisse", taille=10, couleur=SANG_FONCE))
    s += g("7,8", flux(FLUX_VG_AO, SANG_FONCE))
    s += g("7", cercle_signal(*P_AORTIQUE, 14) + texte(200, 294, "aorte → tout le corps", taille=10, couleur=SANG_FONCE))
    s += g("8", texte(200, 294, "la circulation complète", taille=10))
    return svg(s, "Anatomie du cœur et trajet du sang")


# ------------------------------------------------------------------ interventions cardiaques
def pontage_coronarien():
    s = coeur_face() + etiquettes_face()
    # 1. état initial : arbre coronaire et territoires irrigués
    s += g("1", territoires() + flux_coronaires())
    # 2. lésion : plaque sur l'IVA proximale, territoire en ischémie
    plaque_iva = f'<ellipse cx="244" cy="188" rx="5.5" ry="8" fill="{PLAQUE}" stroke="{PLAQUE_TRAIT}" stroke-width="1.5"/>'
    s += g("2-5", plaque_iva + flux(CD) + flux(CX) + flux("M222 160 L240 172 C242 176 243 180 244 182"))
    s += g("2-4", f'<path d="{TERR_IVA}" fill="{ISCH}" opacity=".5" class="signal"/>')
    s += g("2", texte(200, 294, "le territoire de l'IVA manque d'oxygène (ischémie)", taille=10))
    s += g("2", texte(150, 168, "plaque", "end", taille=10, couleur=PLAQUE_TRAIT) + chemin("M152 166 L238 186", PLAQUE_TRAIT, 1))
    # 3. greffons possibles
    s += g("3", chemin("M6 132 Q40 118 76 132", "#d84315", 6) + texte(4, 146, "artère thoracique", "start", 8.5, "#bf360c")
           + texte(4, 156, "interne (thorax)", "start", 8.5, "#bf360c")
           + chemin("M6 170 Q40 158 76 170", GREFFON, 6) + texte(4, 184, "ou veine saphène", "start", 8.5, GREFFON)
           + texte(200, 294, "greffons possibles : une artère du thorax ou une veine de la jambe", taille=10))
    # 4-5. geste : l'artère thoracique interne gauche est suturée sur l'IVA en aval de la plaque
    pont = "M332 74 C326 118 294 168 250 216"
    s += g("4-5", chemin(pont, "#bf360c", 6.5, ' pathLength="1" class="trace"') + chemin(pont, "#ff8a65", 3, ' pathLength="1" class="trace"')
           + '<circle cx="250" cy="216" r="4" fill="none" stroke="#263238" stroke-width="1.4"/>')
    s += g("4", texte(200, 294, "anastomose : le pont est cousu sur l'IVA après la plaque", taille=10))
    s += g("5", flux(pont) + flux("M250 216 C248 240 251 274 260 294")
           + f'<path d="{TERR_IVA}" fill="#fdd835" opacity=".3"/>'
           + texte(200, 284, "le sang contourne la plaque par le pont :", taille=10, couleur=VERT)
           + texte(200, 296, "la paroi antérieure est de nouveau irriguée", taille=10, couleur=VERT))
    return svg(s, "Pontage aorto-coronarien")


def coronarographie():
    s = coeur_face() + etiquettes_face()
    s += g("1-2", flux_coronaires())
    catheter = "M300 300 L300 76 C300 44 282 30 252 30 C222 30 190 46 192 96 C194 124 204 144 214 152 L222 160"
    s += g("2-5", chemin(catheter, "#fff", 6, ' pathLength="1" class="trace"') + chemin(catheter, "#212121", 3, ' pathLength="1" class="trace"'))
    s += g("2", texte(200, 284, "cathéter introduit par l'artère du poignet (radiale)", taille=9.5, couleur="#212121")
           + texte(200, 296, "ou de l'aine (fémorale), jusqu'à l'aorte", taille=9.5, couleur="#212121"))
    s += g("3", cercle_signal(222, 160, 9) + texte(200, 294, "entrée (ostium) de la coronaire gauche", taille=10))
    opacifie = "".join(chemin(d, "#ffd54f", l) for d, l in ((TC, 8), (IVA, 7), (CX, 6), (DIAG, 4.5), (DIAG2, 3.5), (MARGINALE, 4)))
    s += g("4-5", opacifie)
    s += g("4", texte(200, 294, "le produit de contraste dessine les artères aux rayons X", taille=10, couleur="#8a6d00"))
    s += g("5", f'<ellipse cx="247" cy="226" rx="10" ry="8" fill="none" stroke="{ROUGE}" stroke-width="2.5" class="signal"/>'
           + texte(200, 294, "un rétrécissement apparaît comme un amincissement", taille=10, couleur=ROUGE))
    return svg(s, "Coronarographie")


def greffe_cardiaque():
    s = ""
    s += g("1-2", '<g transform="translate(200 170) scale(1.07) translate(-200 -170)">' + coeur_face(pale=True, battement="bat faible") + "</g>")
    s += g("1", texte(200, 294, "cœur malade, dilaté, qui pompe mal", taille=10, couleur="#5d4037"))
    boite = ('<rect x="300" y="196" width="94" height="96" rx="10" fill="#e3f2fd" stroke="#64b5f6" stroke-width="2"/>'
             f'<g transform="translate(347 254) scale(.24) translate(-200 -170)"><path d="{CONTOUR}" fill="#e39b8d" stroke="{MUSCLE_TRAIT}" stroke-width="6"/></g>'
             + texte(347, 212, "cœur du donneur", taille=9))
    s += g("2-3", boite)
    moignons = (chemin("M114 14 L114 104", VEINE, 26) + chemin("M106 300 L108 250", VEINE, 26)
                + chemin("M194 130 C192 116 192 106 192 96 C190 46 222 30 252 30 C282 30 300 44 300 76 L300 300", SANG, 25)
                + chemin("M214 146 L230 112 L240 94", VEINE, 23) + chemin(AP_GAUCHE, VEINE, 14)
                + chemin("M354 108 L304 110", PAROI, 13) + chemin("M354 142 L304 142", PAROI, 13))
    s += g("3", moignons + f'<path d="{CONTOUR}" fill="none" stroke="#bcaaa4" stroke-width="2" stroke-dasharray="5 5"/>'
           + texte(200, 200, "cœur malade retiré", couleur="#5d4037"))
    s += noms("3", noms_vaisseaux_haut(), nom(396, 124, "veines|pulmonaires", (338, 114), "end"))
    s += g("4-5", '<g class="glisse" style="--dx:150px;--dy:80px">' + coeur_face() + "</g>")
    s += g("4", "".join(f'<line x1="{x-9}" y1="{y}" x2="{x+9}" y2="{y}" stroke="#212121" stroke-width="2.5" stroke-dasharray="2 2"/>'
                        for x, y in [(194, 132), (216, 144), (114, 104), (108, 250), (304, 110), (304, 142)])
           + texte(200, 294, "sutures aux gros vaisseaux et aux oreillettes", taille=10, couleur=VERT))
    s += noms("5", noms_face())
    s += g("5", flux_coronaires() + flux(FLUX_AORTE) + texte(200, 294, "le nouveau cœur bat", taille=10, couleur=VERT))
    return svg(s, "Greffe cardiaque")


def heartmate():
    s = '<g transform="translate(40 6) scale(.82)">' + coeur_coupe(cavite_vg=VG_DILATE, pale=True, battement="bat faible")
    s += noms("", noms_cavites_coupe(), nom(396, 14, "aorte", (290, 34), "end", 10), nom(98, 24, "veine cave|supérieure", (114, 30), "end", 10))
    pompe = (f'<path d="M250 300 L252 270" stroke="{METAL}" stroke-width="10" stroke-linecap="round"/>'
             f'<circle cx="250" cy="318" r="20" fill="{PROTH}" stroke="#263238" stroke-width="3"/>'
             '<circle cx="250" cy="318" r="8" fill="#eceff1"/>')
    s += g("1", flux(FLUX_VG_AO, SANG_FONCE, " lent"))
    s += g("2-5", pompe)
    greffon = "M230 324 C150 344 112 262 150 222 C170 200 186 170 196 140"
    s += g("3-5", chemin(greffon, "#90a4ae", 9, ' pathLength="1" class="trace"'))
    s += g("3-5", flux("M262 236 Q256 256 252 276", SANG_FONCE) + flux(greffon, SANG_FONCE) + flux(FLUX_AORTE, SANG_FONCE))
    s += "</g>"
    s += noms("2-5", nom(330, 210, "pointe du cœur|(apex)", (254, 270), "middle"))
    s += g("1", texte(200, 294, "le VG est dilaté et pompe trop faiblement", taille=10, couleur="#5d4037"))
    s += g("2", texte(100, 294, "pompe à la pointe du VG", taille=10, couleur="#263238") + chemin("M156 288 L228 270", "#455a64", 1))
    s += g("3", texte(60, 150, "tube vers", taille=10) + texte(60, 162, "l'aorte", taille=10))
    s += g("4-5", chemin("M258 268 Q296 296 324 272", "#263238", 3, ' pathLength="1" class="trace"')
           + '<rect x="322" y="250" width="44" height="30" rx="5" fill="#eceff1" stroke="#263238" stroke-width="2"/>'
           + '<rect x="372" y="240" width="16" height="22" rx="3" fill="#ffcc80" stroke="#8d6e63"/><rect x="372" y="266" width="16" height="22" rx="3" fill="#ffcc80" stroke="#8d6e63"/>')
    s += g("4", texte(344, 244, "contrôleur", taille=10) + texte(380, 234, "batteries", taille=9) + texte(150, 294, "câble à travers la peau", taille=10))
    s += g("5", texte(140, 294, "la pompe aide le VG en continu", taille=10, couleur=VERT))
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
    s += mini_coeur(150, 28, [P_AORTIQUE, P_PULMONAIRE], 0.26)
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
