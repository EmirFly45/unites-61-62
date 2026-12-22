"""Génère les dessins animés des opérations (data/pocket/animations/<id>.svg).

Règles :
- chaque élément qui n'apparaît qu'à certaines étapes est un <g data-e="1-3"> ;
- les classes d'animation (flux, bat, cuspe-g, trace, gonfle, glisse, pulse) sont
  définies dans css/animations.css et posées sur des éléments SANS data-e ;
- le texte des étapes est dans data/pocket/interventions.json (même numérotation).

Usage : python outils/generer_animations.py   (depuis la racine du projet)
"""
import os

SORTIE = os.path.join("data", "pocket", "animations")

SANG = "#c62828"; SANG_CLAIR = "#f8d4cf"; PAROI = "#b23a3a"
VEINE = "#3f6fd1"; GREFFON = "#2e86de"; PROTH = "#78909c"; PROTH_CLAIR = "#cfd8dc"
PLAQUE = "#e1b12c"; COEUR = "#e9a093"; COEUR_PALE = "#d8b7b0"; ISCH = "#8d8d8d"
POUMON = "#f3b6b0"; POUMON_TRAIT = "#c97a73"; LESION = "#6a1b9a"; METAL = "#455a64"
CAILLOT = "#6d1b1b"; PEAU = "#f1d2bd"; PEAU_TRAIT = "#b98d72"; NECROSE = "#4e342e"


def g(etapes, contenu, extra=""):
    """Groupe visible seulement aux étapes indiquées ("" = toujours)."""
    e = f' data-e="{etapes}"' if etapes else ""
    return f"<g{e}{extra}>{contenu}</g>"


def chemin(d, couleur, largeur, extra=""):
    return f'<path d="{d}" fill="none" stroke="{couleur}" stroke-width="{largeur}" stroke-linecap="round" stroke-linejoin="round"{extra}/>'


def flux(d, extra=""):
    return f'<path d="{d}" class="flux{extra}"/>'


def texte(x, y, t, ancre="middle", taille=11, couleur="#37474f"):
    return f'<text x="{x}" y="{y}" text-anchor="{ancre}" class="legende-svg" style="font-size:{taille}px;fill:{couleur}">{t}</text>'


def svg(contenu, titre):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" role="img" aria-label="{titre}">'
            f'<rect width="400" height="300" fill="#fff"/>{contenu}</svg>')


# ------------------------------------------------------------------ cœur entier
AORTE = "M185 122 L185 70 Q185 38 221 38 Q257 38 259 74 L262 292"
TRONC_PULM = "M214 128 Q216 98 232 80"
CORPS_COEUR = ("M200 272 C150 242 96 204 100 152 C103 116 131 100 161 105 "
               "C176 108 190 116 200 126 C210 116 225 108 240 105 C270 100 298 116 300 152 C304 204 250 242 200 272 Z")
IVA_1 = "M180 124 Q154 138 152 160"            # artère interventriculaire antérieure, avant la plaque
IVA_2 = "M152 160 Q152 195 175 220 Q190 240 200 258"   # après la plaque
CD = "M196 126 Q244 138 258 186 Q262 210 250 228"      # coronaire droite


def coeur(couleur=COEUR, battement="bat", coronaires=True, flux_cor=""):
    s = chemin(AORTE, SANG, 22) + chemin(TRONC_PULM, VEINE, 16)
    s += f'<path d="{CORPS_COEUR}" fill="{couleur}" stroke="#a75b50" stroke-width="2" class="{battement}"/>'
    if coronaires:
        s += chemin(IVA_1, SANG, 5) + chemin(IVA_2, SANG, 5) + chemin(CD, SANG, 4.5)
        if flux_cor:
            s += g(flux_cor, flux(IVA_1) + flux(IVA_2) + flux(CD))
    return s


def pontage_coronarien():
    s = coeur(flux_cor="")
    s += g("1", flux(IVA_1) + flux(IVA_2) + flux(CD))
    s += g("2-5", '<circle cx="152" cy="160" r="7" fill="%s" stroke="#9c7a12" stroke-width="1.5"/>' % PLAQUE)
    s += g("2-5", flux(IVA_1) + flux(CD))
    s += g("2-4", '<ellipse cx="178" cy="226" rx="30" ry="22" fill="%s" opacity=".55" class="signal"/>' % ISCH
           + texte(178, 262, "manque d'oxygène", taille=10))
    s += g("2", texte(115, 168, "plaque", "end"))
    s += g("3", chemin("M30 262 Q70 240 112 262", GREFFON, 6) + texte(71, 285, "greffon (veine ou artère)"))
    s += g("4-5", chemin("M190 70 C110 70 110 170 158 192", GREFFON, 6, ' pathLength="1" class="trace"'))
    s += g("5", flux("M190 70 C110 70 110 170 158 192") + flux("M158 192 Q166 208 175 220 Q190 240 200 258"))
    s += g("5", texte(98, 112, "pont", "end", couleur=GREFFON))
    return svg(s, "Pontage aorto-coronarien")


def coronarographie():
    s = chemin(AORTE, SANG, 22) + chemin(TRONC_PULM, VEINE, 16)
    s += g("2-5", chemin("M268 300 L262 200 L259 74 Q257 40 221 40 Q188 40 187 74 L187 104", "#263238", 3,
                         ' pathLength="1" class="trace"'))
    s += f'<path d="{CORPS_COEUR}" fill="{COEUR}" stroke="#a75b50" stroke-width="2" class="bat"/>'
    s += chemin(IVA_1, SANG, 5) + chemin(IVA_2, SANG, 5) + chemin(CD, SANG, 4.5)
    s += g("1-2", flux(IVA_1) + flux(IVA_2) + flux(CD))
    s += g("2", texte(330, 285, "cathéter", couleur="#263238"))
    s += g("3", '<circle cx="187" cy="106" r="7" fill="none" stroke="#263238" stroke-width="2" class="signal"/>')
    s += g("4-5", chemin(IVA_1, "#ffe066", 7, ' opacity=".9"') + chemin(IVA_2, "#ffe066", 7, ' opacity=".9"')
           + chemin(CD, "#ffe066", 6, ' opacity=".9"') + texte(330, 40, "produit de contraste", couleur="#8a6d00"))
    s += g("5", '<ellipse cx="258" cy="186" rx="12" ry="9" fill="none" stroke="#d32f2f" stroke-width="2.5" class="signal"/>'
           + texte(290, 172, "rétrécissement", "start", couleur="#d32f2f"))
    return svg(s, "Coronarographie")


# ------------------------------------------------------------------ racine aortique (vue agrandie)
def racine(cx=200, larg=80, vy=170, haut=30, aorte=SANG_CLAIR, paroi=PAROI, ventricule=True, dilatee=False):
    x1, x2 = cx - larg / 2, cx + larg / 2
    s = ""
    if ventricule:
        s += (f'<path d="M{x1} {vy} C{x1-45} {vy+12} {x1-50} 280 {cx} 290 C{x2+50} 280 {x2+45} {vy+12} {x2} {vy}" '
              f'fill="{COEUR}" stroke="#a75b50" stroke-width="2"/>')
    if dilatee:
        s += (f'<path d="M{x1} {haut} L{x1} {vy-70} C{x1-28} {vy-60} {x1-28} {vy-8} {x1} {vy} L{x2} {vy} '
              f'C{x2+28} {vy-8} {x2+28} {vy-60} {x2} {vy-70} L{x2} {haut} Z" fill="{aorte}" stroke="{paroi}" stroke-width="3"/>')
    else:
        s += f'<rect x="{x1}" y="{haut}" width="{larg}" height="{vy-haut}" fill="{aorte}" stroke="{paroi}" stroke-width="3"/>'
    return s


def cuspides(cx=200, larg=80, vy=170, couleur="#f4e3c8", trait="#b48a5a", raide=False, epais=False):
    x1, x2 = cx - larg / 2, cx + larg / 2
    r = " raide" if raide else ""
    e = 7 if epais else 0
    gch = f'<path d="M{x1} {vy} Q{x1+larg/4} {vy+16+e} {cx-1} {vy+12} Q{x1+larg/4} {vy+5} {x1} {vy} Z" fill="{couleur}" stroke="{trait}" stroke-width="2" class="cuspe-g{r}"/>'
    drt = f'<path d="M{x2} {vy} Q{x2-larg/4} {vy+16+e} {cx+1} {vy+12} Q{x2-larg/4} {vy+5} {x2} {vy} Z" fill="{couleur}" stroke="{trait}" stroke-width="2" class="cuspe-d{r}"/>'
    return gch + drt


def calcaires(cx=200, vy=170):
    return "".join(f'<circle cx="{cx+dx}" cy="{vy+dy}" r="2.6" fill="#8d6e1c"/>' for dx, dy in [(-28, 7), (-18, 11), (22, 9), (30, 6)])


def flux_vertical(cx=200, bas=255, haut=34, extra=""):
    return flux(f"M{cx} {bas} L{cx} {haut}", extra)


def anneau_prothese(cx=200, larg=80, vy=170):
    return (f'<ellipse cx="{cx}" cy="{vy+4}" rx="{larg/2+3}" ry="7" fill="none" stroke="{PROTH}" stroke-width="5"/>')


def remplacement_valve_aortique():
    s = racine()
    s += g("1", cuspides() + flux_vertical())
    s += g("2", cuspides(couleur="#e8d9a8", trait="#8d6e1c", raide=True, epais=True) + calcaires()
           + flux_vertical(extra=" lent") + texte(250, 110, "valve malade", "start"))
    s += g("3", '<path d="M160 170 L240 170" stroke="#a75b50" stroke-width="2" stroke-dasharray="4 4"/>'
           + texte(250, 110, "valve retirée", "start"))
    s += g("4-5", anneau_prothese() + cuspides(couleur="#c8e6c9", trait="#2e7d32"))
    s += g("4", texte(250, 110, "nouvelle valve", "start", couleur="#2e7d32")
           + texte(250, 126, "mécanique ou biologique", "start", taille=10))
    s += g("5", flux_vertical())
    s += texte(200, 22, "aorte") + texte(200, 250, "ventricule gauche")
    return svg(s, "Remplacement de la valve aortique")


def ross():
    # racine aortique à gauche (cx=120), racine pulmonaire à droite (cx=290)
    s = racine(cx=120, larg=64, vy=170) + racine(cx=290, larg=56, vy=150, haut=30, aorte="#d6e0fb", paroi=VEINE, ventricule=False)
    s += f'<path d="M262 150 C232 170 236 260 290 285 C344 260 348 170 318 150" fill="{COEUR}" stroke="#a75b50" stroke-width="2"/>'
    s += texte(120, 22, "aorte") + texte(290, 22, "artère pulmonaire")
    s += g("1", cuspides(120, 64, 170) + flux_vertical(120))
    s += g("1-3", cuspides(290, 56, 150, couleur="#e3eaff", trait=VEINE) + flux_vertical(290, 250, 34))
    s += g("2", cuspides(120, 64, 170, couleur="#e8d9a8", trait="#8d6e1c", raide=True, epais=True)
           + calcaires(120) + texte(120, 205, "valve aortique malade"))
    s += g("3", '<path d="M88 170 L152 170" stroke="#a75b50" stroke-width="2" stroke-dasharray="4 4"/>'
           + texte(120, 205, "valve aortique retirée"))
    s += g("4-6", '<g class="glisse" style="--dx:170px;--dy:-20px">' + cuspides(120, 64, 170, couleur="#e3eaff", trait=VEINE) + "</g>")
    s += g("4", '<path d="M262 150 L318 150" stroke="#a75b50" stroke-width="2" stroke-dasharray="4 4"/>'
           + texte(205, 120, "valve pulmonaire déplacée") + chemin("M262 118 L160 150", "#90a4ae", 1.5, ' stroke-dasharray="3 3"'))
    s += g("5-6", cuspides(290, 56, 150, couleur="#e1bee7", trait="#7b1fa2"))
    s += g("5", texte(290, 205, "homogreffe humaine", couleur="#7b1fa2"))
    s += g("6", flux_vertical(120) + flux_vertical(290, 250, 34))
    return svg(s, "Intervention de Ross")


def coronaires_racine(cx=200, larg=80, y=128, couleur=SANG):
    x1, x2 = cx - larg / 2, cx + larg / 2
    return chemin(f"M{x1} {y} Q{x1-30} {y-6} {x1-62} {y+20}", couleur, 6) + chemin(f"M{x2} {y} Q{x2+30} {y-6} {x2+62} {y+20}", couleur, 6)


def tube_prothese(cx=200, larg=80, haut=30, bas=172):
    x1 = cx - larg / 2
    stries = "".join(f'<line x1="{x1}" y1="{y}" x2="{x1+larg}" y2="{y}" stroke="#90a4ae" stroke-width="1.2"/>' for y in range(haut + 10, bas, 9))
    return f'<rect x="{x1}" y="{haut}" width="{larg}" height="{bas-haut}" fill="{PROTH_CLAIR}" stroke="{PROTH}" stroke-width="3"/>' + stries


def bentall():
    s = (f'<path d="M160 170 C115 182 110 280 200 290 C290 280 285 182 240 170" fill="{COEUR}" stroke="#a75b50" stroke-width="2"/>')
    s += g("1", racine(ventricule=False) + coronaires_racine() + cuspides() + flux_vertical()
           + texte(320, 70, "racine de l'aorte", "middle") + texte(320, 84, "et artères coronaires", taille=10))
    s += g("2", racine(ventricule=False, dilatee=True) + coronaires_racine(larg=110)
           + cuspides(couleur="#e8d9a8", trait="#8d6e1c", raide=True, epais=True) + texte(320, 70, "racine et valve malades"))
    s += g("3", f'<rect x="160" y="30" width="80" height="46" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="3"/>'
           + '<path d="M160 170 L240 170" stroke="#a75b50" stroke-width="2" stroke-dasharray="4 4"/>'
           + chemin("M100 128 Q76 122 54 148", SANG, 6) + chemin("M300 128 Q324 122 346 148", SANG, 6)
           + '<circle cx="100" cy="128" r="8" fill="none" stroke="%s" stroke-width="2.5"/><circle cx="300" cy="128" r="8" fill="none" stroke="%s" stroke-width="2.5"/>' % (SANG, SANG)
           + texte(200, 120, "racine et valve retirées") + texte(200, 136, "coronaires détachées", taille=10))
    s += g("4-6", f'<rect x="160" y="30" width="80" height="46" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="3"/>'
           + '<g class="glisse" style="--dy:-60px">' + tube_prothese(haut=76) + anneau_prothese() + cuspides(couleur="#c8e6c9", trait="#2e7d32") + "</g>")
    s += g("4", chemin("M100 128 Q76 122 54 148", SANG, 6) + chemin("M300 128 Q324 122 346 148", SANG, 6)
           + texte(320, 60, "tube avec valve", couleur=PROTH))
    s += g("5-6", chemin("M160 128 Q120 122 54 148", SANG, 6, ' pathLength="1" class="trace"')
           + chemin("M240 128 Q280 122 346 148", SANG, 6, ' pathLength="1" class="trace"'))
    s += g("5", texte(200, 20, "coronaires réimplantées sur le tube"))
    s += g("6", flux_vertical() + flux("M160 128 Q120 122 54 148") + flux("M240 128 Q280 122 346 148"))
    return svg(s, "Intervention de Bentall")


def tirone_david():
    s = (f'<path d="M160 170 C115 182 110 280 200 290 C290 280 285 182 240 170" fill="{COEUR}" stroke="#a75b50" stroke-width="2"/>')
    s += g("1", racine(ventricule=False, dilatee=True) + cuspides() + texte(320, 70, "racine dilatée")
           + texte(320, 84, "valve du patient saine", taille=10, couleur="#2e7d32"))
    s += g("2", f'<rect x="160" y="30" width="80" height="46" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="3"/>'
           + '<path d="M128 100 C130 140 150 165 160 170 M272 100 C270 140 250 165 240 170" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="4 4"/>' % PAROI
           + cuspides() + texte(320, 70, "paroi dilatée retirée") + texte(320, 84, "valve conservée", taille=10, couleur="#2e7d32"))
    s += g("3-5", f'<rect x="160" y="30" width="80" height="46" fill="{SANG_CLAIR}" stroke="{PAROI}" stroke-width="3"/>'
           + '<g class="glisse" style="--dy:-70px">' + tube_prothese(haut=76) + "</g>")
    s += g("3", cuspides() + texte(320, 70, "tube prothétique", couleur=PROTH) + texte(320, 84, "placé autour de la valve", taille=10))
    s += g("4-5", cuspides())
    s += g("4", texte(320, 70, "valve fixée", couleur="#2e7d32") + texte(320, 84, "dans le tube", taille=10)
           + "".join(f'<line x1="{x}" y1="166" x2="{x+4}" y2="176" stroke="#263238" stroke-width="1.5"/>' for x in (164, 174, 226, 236)))
    s += g("5", flux_vertical())
    return svg(s, "Intervention de Tirone David")


def endocardite():
    s = racine()
    s += g("1", cuspides() + flux_vertical())
    s += g("2", cuspides() + "".join(
        f'<circle cx="{x}" cy="{y}" r="3.2" fill="{LESION}" class="pulse"/>' for x, y in [(172, 182), (182, 186), (222, 184), (230, 180), (193, 179)])
           + texte(250, 110, "bactéries", "start", couleur=LESION))
    s += g("3", '<path d="M160 170 Q170 190 178 178 L186 184" fill="#efe0cc" stroke="#8d6e63" stroke-width="2"/>'
           '<path d="M240 170 Q226 186 218 176" fill="#efe0cc" stroke="#8d6e63" stroke-width="2"/>'
           '<ellipse cx="190" cy="186" rx="10" ry="7" fill="%s" opacity=".85"/>' % LESION
           + flux_vertical(extra=" lent") + chemin("M200 175 L200 245", "#e53935", 2, ' stroke-dasharray="3 4"')
           + texte(250, 110, "valve détruite", "start"))
    s += g("4-5", anneau_prothese() + cuspides(couleur="#c8e6c9", trait="#2e7d32"))
    s += g("4", texte(250, 110, "valve réparée", "start", couleur="#2e7d32") + texte(250, 126, "ou remplacée", "start", couleur="#2e7d32"))
    s += g("5", flux_vertical())
    s += texte(200, 22, "aorte") + texte(200, 250, "ventricule")
    return svg(s, "Chirurgie de l'endocardite")


def thorax():
    return ('<path d="M95 20 Q60 40 55 120 L60 285 L340 285 L345 120 Q340 40 305 20 Z" fill="#fbf1ea" stroke="#d7b9a6" stroke-width="2"/>'
            '<path d="M200 25 L200 280" stroke="#eadbd0" stroke-width="10"/>')


def greffe_cardiaque():
    s = thorax()
    coeur_malade = (f'<g transform="translate(200 160) scale(1.08) translate(-200 -165)">'
                    f'<path d="{CORPS_COEUR}" fill="{COEUR_PALE}" stroke="#8d6e63" stroke-width="2" class="bat faible"/></g>')
    s += g("1-2", chemin(AORTE, SANG, 18) + coeur_malade)
    s += g("1", texte(200, 292, "cœur malade", couleur="#5d4037"))
    s += g("2-3", '<rect x="300" y="200" width="92" height="80" rx="10" fill="#e3f2fd" stroke="#64b5f6" stroke-width="2"/>'
           f'<g transform="translate(346 245) scale(.28) translate(-200 -180)"><path d="{CORPS_COEUR}" fill="{COEUR}" stroke="#a75b50" stroke-width="5"/></g>'
           + texte(346, 214, "cœur du donneur", taille=9))
    s += g("3", chemin("M185 122 L185 112 M259 100 L259 120", SANG, 18) + texte(200, 170, "cœur malade retiré")
           + '<path d="M120 150 C120 110 280 110 280 150 C280 220 200 260 200 260 C200 260 120 220 120 150 Z" fill="none" stroke="#bcaaa4" stroke-width="2" stroke-dasharray="5 5"/>')
    s += g("4-5", chemin(AORTE, SANG, 18) + f'<g class="glisse" style="--dx:146px;--dy:80px"><path d="{CORPS_COEUR}" fill="{COEUR}" stroke="#a75b50" stroke-width="2" class="bat"/></g>')
    s += g("4", "".join(f'<line x1="{x-5}" y1="{y}" x2="{x+5}" y2="{y}" stroke="#263238" stroke-width="2"/>' for x, y in [(185, 114), (259, 98), (228, 84)])
           + texte(200, 292, "cœur du donneur raccordé", couleur="#2e7d32"))
    s += g("5", chemin(IVA_1, SANG, 5) + chemin(IVA_2, SANG, 5) + chemin(CD, SANG, 4.5) + flux(IVA_1) + flux(IVA_2) + flux(CD)
           + flux("M185 122 L185 70 Q185 38 221 38 Q257 38 259 74 L262 280"))
    return svg(s, "Greffe cardiaque")


def heartmate():
    s = thorax()
    s += chemin(AORTE, SANG, 18)
    s += f'<g transform="translate(200 160) scale(1.06) translate(-200 -165)"><path d="{CORPS_COEUR}" fill="{COEUR_PALE}" stroke="#8d6e63" stroke-width="2" class="bat faible"/></g>'
    s += g("1", flux("M185 112 L185 70 Q185 38 221 38 Q257 38 259 74 L262 280", " lent") + texte(200, 292, "le ventricule gauche pompe trop faiblement", couleur="#5d4037"))
    pompe = f'<circle cx="168" cy="252" r="17" fill="{PROTH}" stroke="#37474f" stroke-width="2.5"/><circle cx="168" cy="252" r="6" fill="#eceff1"/>'
    s += g("2-5", pompe)
    s += g("2", texte(120, 290, "pompe à la pointe du cœur", couleur="#37474f"))
    tube = "M156 242 C70 220 88 70 180 84"
    s += g("3-5", chemin(tube, "#90a4ae", 8, ' pathLength="1" class="trace"'))
    s += g("3", texte(60, 120, "tube vers l'aorte", couleur="#37474f"))
    s += g("3-5", flux(tube) + flux("M185 84 L185 70 Q185 38 221 38 Q257 38 259 74 L262 280"))
    s += g("4-5", chemin("M176 266 Q220 300 312 268", "#37474f", 3, ' pathLength="1" class="trace"')
           + '<rect x="310" y="246" width="44" height="34" rx="5" fill="#eceff1" stroke="#37474f" stroke-width="2"/>'
           + '<rect x="358" y="238" width="16" height="24" rx="3" fill="#ffcc80" stroke="#8d6e63"/><rect x="358" y="266" width="16" height="24" rx="3" fill="#ffcc80" stroke="#8d6e63"/>')
    s += g("4", texte(332, 236, "contrôleur", taille=10) + texte(366, 232, "batteries", taille=9) + texte(250, 296, "câble à travers la peau", taille=10))
    s += g("5", texte(200, 18, "la pompe aide le cœur en continu", couleur="#2e7d32"))
    return svg(s, "Assistance ventriculaire gauche HeartMate 3")


# ------------------------------------------------------------------ artère droite (vue en coupe)
Y0, R = 150, 24


def artere(x1=20, x2=380, couleur=SANG_CLAIR):
    return (f'<rect x="{x1}" y="{Y0-R}" width="{x2-x1}" height="{2*R}" fill="{couleur}"/>'
            f'<line x1="{x1}" y1="{Y0-R}" x2="{x2}" y2="{Y0-R}" stroke="{PAROI}" stroke-width="4"/>'
            f'<line x1="{x1}" y1="{Y0+R}" x2="{x2}" y2="{Y0+R}" stroke="{PAROI}" stroke-width="4"/>')


def plaque(x=200, larg=70, haut=18, complete=False):
    h = R if complete else haut
    return (f'<path d="M{x-larg/2} {Y0-R} Q{x} {Y0-R+2*h} {x+larg/2} {Y0-R} Z" fill="{PLAQUE}" stroke="#9c7a12" stroke-width="1.5"/>'
            f'<path d="M{x-larg/2} {Y0+R} Q{x} {Y0+R-2*h} {x+larg/2} {Y0+R} Z" fill="{PLAQUE}" stroke="#9c7a12" stroke-width="1.5"/>')


def flux_h(x1, x2, extra=""):
    return flux(f"M{x1} {Y0} L{x2} {Y0}", extra)


def anevrisme():
    s = g("1", artere() + flux_h(25, 375))
    paroi = ('M20 126 L140 126 C160 126 165 66 200 66 C235 66 240 126 260 126 L380 126 '
             'M20 174 L140 174 C160 174 165 234 200 234 C235 234 240 174 260 174 L380 174')
    fond = 'M20 126 L140 126 C160 126 165 66 200 66 C235 66 240 126 260 126 L380 126 L380 174 L260 174 C240 174 235 234 200 234 C165 234 160 174 140 174 L20 174 Z'
    s += g("2,4,5", f'<path d="{fond}" fill="{SANG_CLAIR}"/><path d="{paroi}" fill="none" stroke="{PAROI}" stroke-width="4"/>')
    s += g("3", artere())  # la portion dilatée est remplacée : plus de sac
    s += g("2", flux_h(25, 375, " lent") + texte(200, 56, "portion dilatée (anévrisme)"))
    s += g("3", tube_prothese_h(140, 260) + flux_h(25, 375) + texte(200, 270, "1re solution : prothèse vasculaire", couleur=PROTH))
    s += g("4", chemin("M0 150 L235 150", "#263238", 3, ' pathLength="1" class="trace"')
           + texte(200, 270, "2e solution : endoprothèse amenée par l'intérieur", couleur=METAL))
    s += g("5", '<g class="gonfle">' + endoprothese(120, 280) + "</g>" + flux_h(25, 375)
           + texte(200, 270, "l'endoprothèse se déploie : le sang passe dedans", couleur=METAL))
    return svg(s, "Anévrisme de l'aorte")


def tube_prothese_h(x1, x2):
    stries = "".join(f'<line x1="{x}" y1="{Y0-R}" x2="{x}" y2="{Y0+R}" stroke="#90a4ae" stroke-width="1.2"/>' for x in range(x1 + 8, x2, 9))
    return (f'<rect x="{x1}" y="{Y0-R}" width="{x2-x1}" height="{2*R}" fill="{PROTH_CLAIR}" stroke="{PROTH}" stroke-width="3"/>' + stries)


def endoprothese(x1, x2, r=R - 3):
    zz = " ".join(f"L{x} {Y0-r if i % 2 else Y0+r}" for i, x in enumerate(range(x1 + 10, x2, 10)))
    return (f'<rect x="{x1}" y="{Y0-r}" width="{x2-x1}" height="{2*r}" fill="#eceff1" stroke="{METAL}" stroke-width="2" opacity=".95"/>'
            f'<path d="M{x1} {Y0+r} {zz}" fill="none" stroke="{METAL}" stroke-width="1.6"/>')


def pontage_arteriel_mi():
    s = artere()
    s += g("1", flux_h(25, 375))
    s += g("2-4", plaque(200, 90, complete=True) + flux_h(25, 150))
    s += g("2-3", f'<rect x="246" y="{Y0-R+2}" width="132" height="{2*R-4}" fill="#e0e0e0" opacity=".8"/>' + texte(312, 200, "plus de sang", couleur="#757575"))
    s += g("2", texte(200, 200, "zone bouchée"))
    pont = "M110 126 C130 30 270 30 290 126"
    s += g("3-4", chemin(pont, GREFFON, 12, ' pathLength="1" class="trace"') + texte(200, 40, "dérivation (greffon)", couleur=GREFFON))
    s += g("4", flux(pont) + flux_h(250, 375))
    return svg(s, "Pontage artériel du membre inférieur")


def endarteriectomie():
    s = f'<rect x="20" y="{Y0-R}" width="360" height="{2*R}" fill="{SANG_CLAIR}"/>'
    s += f'<line x1="20" y1="{Y0+R}" x2="380" y2="{Y0+R}" stroke="{PAROI}" stroke-width="4"/>'
    s += g("1,4", f'<line x1="20" y1="{Y0-R}" x2="380" y2="{Y0-R}" stroke="{PAROI}" stroke-width="4"/>')
    s += g("2-3", f'<line x1="20" y1="{Y0-R}" x2="150" y2="{Y0-R}" stroke="{PAROI}" stroke-width="4"/>'
           f'<line x1="250" y1="{Y0-R}" x2="380" y2="{Y0-R}" stroke="{PAROI}" stroke-width="4"/>'
           f'<path d="M150 {Y0-R} Q160 {Y0-R-40} 185 {Y0-R-46}" fill="none" stroke="{PAROI}" stroke-width="4"/>'
           f'<path d="M250 {Y0-R} Q240 {Y0-R-40} 215 {Y0-R-46}" fill="none" stroke="{PAROI}" stroke-width="4"/>'
           )
    s += g("2", texte(200, 64, "artère ouverte"))
    s += g("1-2", plaque(200, 90, 16) + flux_h(25, 375, " lent"))
    s += g("1", texte(200, 210, "plaque qui bouche l'artère"))
    s += g("3", '<g class="glisse" style="--dy:60px">' + '<path d="M160 70 Q200 40 240 70 Q200 60 160 70 Z" fill="%s" stroke="#9c7a12"/>' % PLAQUE + "</g>"
           + texte(200, 210, "plaque retirée"))
    s += g("4", flux_h(25, 375) + "".join(f'<path d="M{x} {Y0-R-5} l6 10" stroke="#263238" stroke-width="1.8"/>' for x in range(160, 245, 12))
           + texte(200, 210, "artère refermée : le sang passe"))
    return svg(s, "Endartériectomie")


def angioplastie():
    s = artere()
    s += g("1-2", plaque(200, 80, 16) + flux_h(25, 375, " lent"))
    s += g("1", texte(200, 210, "artère rétrécie par une plaque"))
    s += g("2-3", chemin("M0 150 L280 150", "#263238", 2.5, ' pathLength="1" class="trace"'))
    s += g("2", '<rect x="172" y="146" width="56" height="8" rx="4" fill="#90caf9" stroke="#1565c0"/>' + texte(200, 210, "ballonnet dégonflé"))
    s += g("3", plaque(200, 90, 6) + '<ellipse cx="200" cy="150" rx="34" ry="17" fill="#90caf9" stroke="#1565c0" stroke-width="2" class="gonfle"/>'
           + texte(200, 210, "ballonnet gonflé : la plaque est écrasée"))
    s += g("4-5", plaque(200, 90, 6) + endoprothese(160, 240, r=17))
    s += g("4", texte(200, 210, "stent laissé en place"))
    s += g("5", flux_h(25, 375) + texte(200, 210, "l'artère reste ouverte"))
    return svg(s, "Angioplastie et stent")


def fogarty():
    s = artere()
    caillot = '<path d="M215 128 C235 120 262 126 270 140 C278 156 262 176 240 172 C222 176 206 164 210 148 C208 138 210 132 215 128 Z" fill="%s"/>' % CAILLOT
    s += g("1-3", caillot + flux_h(25, 200))
    s += g("1", texte(240, 210, "caillot récent", couleur=CAILLOT))
    s += g("2-3", chemin("M40 150 L320 150", "#263238", 2.5, ' pathLength="1" class="trace"'))
    s += g("2", texte(200, 210, "la sonde passe au-delà du caillot"))
    s += g("3", '<ellipse cx="312" cy="150" rx="14" ry="18" fill="#90caf9" stroke="#1565c0" stroke-width="2" class="gonfle"/>' + texte(312, 200, "ballonnet gonflé"))
    s += g("4", '<g class="glisse" style="--dx:230px">' + chemin("M40 150 L82 150", "#263238", 2.5)
           + '<ellipse cx="82" cy="150" rx="14" ry="18" fill="#90caf9" stroke="#1565c0" stroke-width="2"/>'
           + '<g transform="translate(-160 0)">' + caillot + "</g></g>" + texte(200, 210, "en reculant, la sonde ramène le caillot"))
    s += g("5", flux_h(25, 375) + texte(200, 210, "le sang circule de nouveau"))
    return svg(s, "Embolectomie à la sonde de Fogarty")


# ------------------------------------------------------------------ jambe
JAMBE_HAUT = "M162 10 L252 10 L246 140 Q244 160 240 185 L196 185 Q190 160 190 140 Z"
JAMBE_BAS = "M196 185 L240 185 L234 252 L292 264 Q304 280 288 290 L206 290 Q194 272 200 252 Z"
ART_JAMBE_1 = "M214 14 L211 140 Q210 162 214 185"
ART_JAMBE_2 = "M214 185 L216 252 L262 274"


def jambe(bas_visible="", necrose=""):
    s = f'<path d="{JAMBE_HAUT}" fill="{PEAU}" stroke="{PEAU_TRAIT}" stroke-width="2"/>'
    s += g(bas_visible, f'<path d="{JAMBE_BAS}" fill="{PEAU}" stroke="{PEAU_TRAIT}" stroke-width="2"/>' + chemin(ART_JAMBE_2, SANG, 5))
    if necrose:
        s += g(necrose, '<path d="M200 225 L236 225 L234 252 L292 264 Q304 280 288 290 L206 290 Q194 272 200 252 Z" fill="%s" opacity=".75" class="signal"/>' % NECROSE)
    s += chemin(ART_JAMBE_1, SANG, 5)
    return s


def pontage_femoral():
    s = jambe()
    s += g("1", flux(ART_JAMBE_1) + flux(ART_JAMBE_2))
    s += g("1", texte(150, 60, "artère de la cuisse", "end"))
    s += g("2-4", f'<rect x="204" y="62" width="14" height="44" rx="5" fill="{PLAQUE}" stroke="#9c7a12"/>' + flux("M214 14 L213 60"))
    s += g("2", texte(150, 86, "artère bouchée", "end") + texte(150, 102, "dans la cuisse", "end"))
    s += g("3-4", chemin("M218 40 C268 80 262 170 220 200", GREFFON, 7, ' pathLength="1" class="trace"'))
    s += g("3", texte(150, 150, "greffon : veine du patient", "end", couleur=GREFFON) + texte(150, 166, "ou greffon synthétique", "end", couleur=GREFFON))
    s += g("4", flux("M218 40 C268 80 262 170 220 200") + flux("M216 200 L216 252 L262 274") + texte(150, 150, "le sang arrive à la jambe", "end", couleur="#2e7d32"))
    return svg(s, "Pontage fémoral")


def amputation():
    s = g("1-3", f'<path d="{JAMBE_BAS}" fill="{PEAU}" stroke="{PEAU_TRAIT}" stroke-width="2"/>' + chemin(ART_JAMBE_2, SANG, 5))
    s += g("2-3", '<path d="M200 225 L236 225 L234 252 L292 264 Q304 280 288 290 L206 290 Q194 272 200 252 Z" fill="%s" opacity=".78" class="signal"/>' % NECROSE)
    s += f'<path d="{JAMBE_HAUT}" fill="{PEAU}" stroke="{PEAU_TRAIT}" stroke-width="2"/>' + chemin(ART_JAMBE_1, SANG, 5)
    s += g("1", flux(ART_JAMBE_1) + flux(ART_JAMBE_2) + texte(300, 120, "circulation normale", "start"))
    s += g("2-3", f'<rect x="206" y="146" width="14" height="22" rx="5" fill="{PLAQUE}" stroke="#9c7a12"/>' + flux("M214 14 L211 140"))
    s += g("2", texte(300, 250, "tissus non viables", "start", couleur=NECROSE) + texte(300, 266, "(gangrène)", "start", couleur=NECROSE))
    s += g("3", chemin("M170 185 L270 185", "#d32f2f", 2.5, ' stroke-dasharray="6 5"') + texte(280, 182, "niveau de coupe", "start", couleur="#d32f2f")
           + texte(280, 198, "(à valider)", "start", taille=9, couleur="#d32f2f"))
    s += g("4", '<path d="M196 184 Q218 206 240 184" fill="%s" stroke="%s" stroke-width="2"/>' % (PEAU, PEAU_TRAIT)
           + texte(256, 214, "partie du membre retirée", "start"))
    return svg(s, "Amputation")


# ------------------------------------------------------------------ poumons
POUMON_D = "M184 70 C160 44 104 52 82 106 C64 152 60 222 72 272 L184 272 Z"     # à gauche de l'écran
POUMON_G = "M216 70 C240 44 296 52 318 106 C336 152 340 222 328 272 L216 272 Z"


def poumons(lobes_retires="", lobe_cache_etapes=None, defs_id="p"):
    """Poumon droit (3 lobes) à gauche de l'écran, poumon gauche (2 lobes) à droite."""
    lobe_cache_etapes = lobe_cache_etapes or {}
    defs = (f'<defs><clipPath id="{defs_id}D"><path d="{POUMON_D}"/></clipPath><clipPath id="{defs_id}G"><path d="{POUMON_G}"/></clipPath></defs>')
    lobes = {
        "D-sup": (f"{defs_id}D", "M40 20 L200 20 L200 128 L40 158 Z"),
        "D-moy": (f"{defs_id}D", "M40 158 L200 128 L200 205 L40 214 Z"),
        "D-inf": (f"{defs_id}D", "M40 214 L200 205 L200 290 L40 290 Z"),
        "G-sup": (f"{defs_id}G", "M200 20 L360 20 L360 150 L200 205 Z"),
        "G-inf": (f"{defs_id}G", "M200 205 L360 150 L360 290 L200 290 Z"),
    }
    s = defs
    for nom, (clip, d) in lobes.items():
        visible = lobe_cache_etapes.get(nom, "")
        s += g(visible, f'<path d="{d}" clip-path="url(#{clip})" fill="{POUMON}" stroke="{POUMON_TRAIT}" stroke-width="1.6"/>')
    s += '<rect x="193" y="8" width="14" height="72" rx="4" fill="#cfd8dc" stroke="#78909c"/>'
    s += chemin("M200 78 L176 108", "#90a4ae", 8) + chemin("M200 78 L224 108", "#90a4ae", 8)
    return s


def lobectomie():
    s = poumons(lobe_cache_etapes={"D-inf": "1-3"})
    s += g("1", texte(120, 290, "poumon droit : 3 lobes", taille=10) + texte(280, 290, "poumon gauche : 2 lobes", taille=10))
    s += g("2-3", f'<circle cx="118" cy="244" r="13" fill="{LESION}" class="pulse"/>')
    s += g("2", texte(118, 290, "lobe atteint (tumeur, infection…)", taille=10))
    s += g("3", '<path d="M40 214 L200 205 L200 290 L40 290 Z" clip-path="url(#pD)" fill="#ef9a9a" stroke="#d32f2f" stroke-width="3" stroke-dasharray="6 4" class="signal"/>' + f'<circle cx="118" cy="244" r="13" fill="{LESION}"/>' + texte(118, 290, "le lobe est retiré", couleur="#d32f2f"))
    s += g("4", texte(118, 290, "les autres lobes restent", couleur="#2e7d32") + '<path d="M72 272 L184 272" stroke="#bdbdbd" stroke-dasharray="4 4"/>')
    return svg(s, "Lobectomie")


def segmentectomie():
    s = poumons()
    seg = "M262 70 L314 92 L322 132 L268 128 Z"
    s += g("1-3", f'<path d="{seg}" fill="#f8c9c4" stroke="{POUMON_TRAIT}" stroke-width="1.5" stroke-dasharray="3 3"/>')
    s += g("1", texte(292, 290, "un segment = une petite partie d'un lobe", taille=10))
    s += g("2-3", f'<circle cx="290" cy="106" r="9" fill="{LESION}" class="pulse"/>')
    s += g("3", f'<path d="{seg}" fill="none" stroke="#d32f2f" stroke-width="3"/>' + texte(292, 290, "seul ce segment est retiré", couleur="#d32f2f"))
    s += g("4", f'<path d="{seg}" fill="#fff" stroke="#bdbdbd" stroke-dasharray="4 4"/>' + texte(292, 290, "le reste du poumon est préservé", couleur="#2e7d32"))
    return svg(s, "Segmentectomie")


def pneumectomie():
    s = poumons(lobe_cache_etapes={"D-sup": "1-3", "D-moy": "1-3", "D-inf": "1-3"})
    s += g("2-3", f'<circle cx="150" cy="140" r="20" fill="{LESION}" class="pulse"/>')
    s += g("2", texte(124, 292, "tumeur étendue", couleur=LESION))
    s += g("3", f'<path d="{POUMON_D}" fill="none" stroke="#d32f2f" stroke-width="3" stroke-dasharray="6 4"/>' + texte(124, 292, "tout le poumon est retiré", couleur="#d32f2f"))
    s += g("4", f'<path d="{POUMON_D}" fill="#fafafa" stroke="#bdbdbd" stroke-dasharray="5 5"/>' + texte(124, 170, "cavité vide", couleur="#9e9e9e")
           + texte(280, 292, "un seul poumon reste", couleur="#2e7d32"))
    return svg(s, "Pneumectomie")


def wedge():
    s = poumons()
    coin = "M330 196 L292 214 L326 244 Z"
    s += g("2-3", f'<circle cx="318" cy="216" r="7" fill="{LESION}" class="pulse"/>')
    s += g("2", texte(280, 292, "petite lésion en périphérie", couleur=LESION))
    s += g("3", f'<path d="{coin}" fill="none" stroke="#d32f2f" stroke-width="3"/>' + texte(280, 292, "découpe en forme de coin", couleur="#d32f2f"))
    s += g("4", f'<path d="{coin}" fill="#fff" stroke="#bdbdbd" stroke-dasharray="4 4"/>' + texte(280, 292, "seul le coin est retiré", couleur="#2e7d32"))
    return svg(s, "Résection en coin (wedge)")


def mediastinoscopie():
    s = '<g opacity=".55">' + poumons(defs_id="m") + "</g>"
    s += '<path d="M150 0 L150 20 Q200 40 250 20 L250 0" fill="%s" stroke="%s" stroke-width="2"/>' % (PEAU, PEAU_TRAIT)
    gangl = [(180, 60), (222, 66), (178, 96), (226, 100)]
    s += "".join(f'<ellipse cx="{x}" cy="{y}" rx="7" ry="5" fill="#a5d6a7" stroke="#2e7d32"/>' for x, y in gangl)
    s += g("1", texte(238, 70, "ganglions du médiastin", "start", couleur="#2e7d32"))
    s += g("2-5", chemin("M188 22 L212 22", "#d32f2f", 3))
    s += g("2", texte(238, 30, "petite incision", "start", couleur="#d32f2f") + texte(238, 46, "à la base du cou", "start", couleur="#d32f2f"))
    s += g("3-4", chemin("M200 14 L214 92", METAL, 7, ' pathLength="1" class="trace"') + texte(238, 100, "endoscope", "start", couleur=METAL))
    s += g("4", f'<ellipse cx="226" cy="100" rx="10" ry="7" fill="none" stroke="#d32f2f" stroke-width="2.5" class="signal"/>' + texte(238, 116, "prélèvement", "start", couleur="#d32f2f"))
    s += g("5", '<circle cx="330" cy="200" r="34" fill="#f1f8e9" stroke="#7cb342" stroke-width="2"/>'
           '<ellipse cx="330" cy="200" rx="10" ry="7" fill="#a5d6a7" stroke="#2e7d32"/>' + texte(330, 252, "analyse du ganglion", couleur="#33691e"))
    return svg(s, "Médiastinoscopie")


def talcage():
    paroi = "M60 30 Q30 150 60 280 L250 280 L250 30 Z"
    s = f'<path d="M40 20 Q5 150 40 290" fill="none" stroke="#bcaaa4" stroke-width="16"/>'
    s += f'<path d="{paroi}" fill="#e3f2fd" stroke="#64b5f6" stroke-width="2"/>'
    s += texte(320, 40, "plèvre", "middle", couleur="#1565c0")
    s += g("1", f'<path d="M66 36 Q38 150 66 274 L244 274 L244 36 Z" fill="{POUMON}" stroke="{POUMON_TRAIT}" stroke-width="2"/>'
           + texte(150, 160, "poumon") + texte(320, 56, "2 feuillets presque collés", taille=10))
    s += g("2-3", f'<path d="M110 70 Q90 150 110 240 L244 240 L244 70 Z" fill="{POUMON}" stroke="{POUMON_TRAIT}" stroke-width="2"/>')
    s += g("2", texte(320, 150, "air ou liquide", couleur="#1565c0") + texte(320, 166, "entre les plèvres", couleur="#1565c0")
           + texte(170, 160, "poumon"))
    s += g("3", chemin("M0 140 L80 150", "#455a64", 6, ' pathLength="1" class="trace"')
           + "".join(f'<circle cx="{x}" cy="{y}" r="3" fill="#fff" stroke="#9e9e9e"/>' for x, y in
                     [(70, 60), (60, 110), (85, 150), (62, 190), (75, 235), (120, 52), (160, 262), (200, 50), (95, 255), (55, 150)])
           + texte(320, 150, "talc injecté", couleur="#455a64") + texte(320, 166, "entre les plèvres", couleur="#455a64"))
    s += g("4-5", f'<path d="M64 34 Q36 150 64 276 L246 276 L246 34 Z" fill="{POUMON}" stroke="#8d6e63" stroke-width="5"/>')
    s += g("4", texte(320, 150, "les plèvres collent", couleur="#5d4037") + texte(320, 166, "entre elles", couleur="#5d4037"))
    s += g("5", texte(320, 150, "l'air ou le liquide", couleur="#2e7d32") + texte(320, 166, "ne peut plus revenir", couleur="#2e7d32"))
    return svg(s, "Talcage ou pleurodèse")


DESSINS = {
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
    for nom, fonction in DESSINS.items():
        with open(os.path.join(SORTIE, nom + ".svg"), "w", encoding="utf-8") as f:
            f.write(fonction())
    print(len(DESSINS), "animations générées dans", SORTIE)
