"""Icônes de l'application jmadkour.org (Android, macOS, iPhone, Windows).

L'icône reprend l'arbre de l'image de partage (assets/og-jmadkour.png) :
houppier de boules vertes, quatre fruits orange, tronc et racines, sur le
bleu nuit du site. Toute la géométrie est dans les coordonnées de cette image
(1200 x 630), puis ramenée à la taille de chaque icône.

Trois variantes :
  - « any »      : carré aux coins arrondis, fond transparent autour ;
                   Chrome et Edge sur ordinateur, Windows, menus ;
  - « maskable » : fond plein jusqu'aux bords, arbre dans la zone sûre
                   (cercle central de 80 %) ; Android découpe l'icône en
                   cercle, en goutte ou en carré selon le téléphone ;
  - « apple »    : fond plein, carré ; l'iPhone et Safari sur Mac arrondissent
                   eux-mêmes les coins.

Utilisation, depuis la racine du dépôt :
    python scripts/application/icones.py
Écrit les PNG dans assets/app/. Conversion SVG -> PNG par rsvg-convert
(paquet librsvg2-bin) ; s'il est absent, le script écrit les SVG à côté,
à convertir avec n'importe quel outil (Inkscape, par exemple).

Les noms des fichiers PNG sont cités dans manifest.webmanifest et dans
_includes/application.html : les garder tels quels.
"""

import os
import shutil
import subprocess
import sys

# --- Géométrie de l'arbre (repère de og-jmadkour.png) -----------------------

CENTRE = (935.0, 305.0)          # milieu de la boîte englobante de l'arbre

# Boules du houppier, du fond vers l'avant : (cx, cy, r)
HOUPPIER = [
    (935, 110, 55),    # sommet
    (865, 158, 71),    # haut gauche
    (1005, 158, 71),   # haut droite
    (790, 296, 47),    # petite boule gauche
    (1080, 296, 47),   # petite boule droite
    (832, 236, 75),    # gauche
    (1038, 236, 75),   # droite
    (935, 276, 79),    # boule centrale, devant
]

FRUITS = [(903, 146, 13), (963, 204, 14), (848, 256, 14), (1030, 281, 14)]

# Tronc : trapèze (haut caché sous la boule centrale)
TRONC = [(914, 330), (956, 330), (962, 438), (908, 438)]

# Racines : polylignes partant du collet
RACINES = [
    [(931, 436), (850, 480), (806, 538)],
    [(850, 480), (792, 468)],
    [(929, 438), (902, 508), (892, 552)],
    [(935, 438), (935, 542)],
    [(941, 438), (970, 508), (980, 552)],
    [(939, 436), (1020, 480), (1064, 538)],
    [(1020, 480), (1078, 468)],
]
EPAISSEUR_RACINE = 11.0          # plus épais que sur l'image de partage, pour
                                 # rester visible sur une icône de 48 pixels

# --- Couleurs (thème sombre du site) -----------------------------------------

FOND_HAUT, FOND_BAS = "#12293a", "#0b1822"
HALO = "#1f5269"
VERT_CLAIR, VERT, VERT_SOMBRE, OMBRE_VERTE = "#4cc283", "#2c9a5f", "#1a6c44", "#0b3a25"
ORANGE_CLAIR, ORANGE, ORANGE_SOMBRE = "#ffb36f", "#ee7832", "#c4521c"
BOIS_SOMBRE, BOIS_CLAIR = "#432c19", "#7b5533"
RACINE = "#a97a43"


def svg(taille, echelle, coins, decalage_y=-6.0):
    """SVG carré de `taille` pixels ; `echelle` : pixels par unité de l'image
    de partage, rapportés à une icône de 512 ; `coins` : rayon des coins
    (0 = fond plein jusqu'aux bords), rapporté à 512."""
    k = taille / 512.0
    s = echelle * k
    cx0, cy0 = CENTRE
    ox, oy = taille / 2.0, taille / 2.0 + decalage_y * k

    def p(x, y):
        return (ox + (x - cx0) * s, oy + (y - cy0) * s)

    out = []
    a = out.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{taille}" height="{taille}" '
      f'viewBox="0 0 {taille} {taille}">')
    a("<defs>")
    a(f'<linearGradient id="fond" x1="0" y1="0" x2="1" y2="1">'
      f'<stop offset="0" stop-color="{FOND_HAUT}"/><stop offset="1" stop-color="{FOND_BAS}"/>'
      f"</linearGradient>")
    hx, hy = p(935, 230)
    a(f'<radialGradient id="halo" cx="{hx:.2f}" cy="{hy:.2f}" r="{250 * s:.2f}" '
      f'gradientUnits="userSpaceOnUse">'
      f'<stop offset="0" stop-color="{HALO}" stop-opacity=".75"/>'
      f'<stop offset="1" stop-color="{HALO}" stop-opacity="0"/></radialGradient>')
    a(f'<radialGradient id="boule" cx=".42" cy=".38" r=".62" fx=".34" fy=".28">'
      f'<stop offset="0" stop-color="{VERT_CLAIR}"/><stop offset=".58" stop-color="{VERT}"/>'
      f'<stop offset="1" stop-color="{VERT_SOMBRE}"/></radialGradient>')
    a(f'<radialGradient id="fruit" cx=".42" cy=".38" r=".62" fx=".32" fy=".28">'
      f'<stop offset="0" stop-color="{ORANGE_CLAIR}"/><stop offset=".5" stop-color="{ORANGE}"/>'
      f'<stop offset="1" stop-color="{ORANGE_SOMBRE}"/></radialGradient>')
    a(f'<linearGradient id="bois" x1="0" y1="0" x2="1" y2="0">'
      f'<stop offset="0" stop-color="{BOIS_SOMBRE}"/><stop offset=".45" stop-color="{BOIS_CLAIR}"/>'
      f'<stop offset="1" stop-color="{BOIS_SOMBRE}"/></linearGradient>')
    a("</defs>")

    r = coins * k
    if r > 0:
        a(f'<rect width="{taille}" height="{taille}" rx="{r:.2f}" fill="url(#fond)"/>')
        a(f'<rect width="{taille}" height="{taille}" rx="{r:.2f}" fill="url(#halo)"/>')
    else:
        a(f'<rect width="{taille}" height="{taille}" fill="url(#fond)"/>')
        a(f'<rect width="{taille}" height="{taille}" fill="url(#halo)"/>')

    # Racines, puis tronc (les racines partent de sous le tronc)
    for ligne in RACINES:
        pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in (p(*q) for q in ligne))
        a(f'<polyline points="{pts}" fill="none" stroke="{RACINE}" '
          f'stroke-width="{EPAISSEUR_RACINE * s:.2f}" stroke-linecap="round" '
          f'stroke-linejoin="round"/>')
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in (p(*q) for q in TRONC))
    a(f'<polygon points="{pts}" fill="url(#bois)"/>')

    # Houppier : chaque boule porte une ombre décalée vers le bas, qui la
    # détache de celles qu'elle recouvre
    for (x, y, rr) in HOUPPIER:
        sx, sy = p(x + 3, y + 8)
        a(f'<circle cx="{sx:.2f}" cy="{sy:.2f}" r="{rr * s:.2f}" fill="{OMBRE_VERTE}" '
          f'fill-opacity=".55"/>')
        bx, by = p(x, y)
        a(f'<circle cx="{bx:.2f}" cy="{by:.2f}" r="{rr * s:.2f}" fill="url(#boule)"/>')

    for (x, y, rr) in FRUITS:
        sx, sy = p(x + 1.5, y + 3)
        a(f'<circle cx="{sx:.2f}" cy="{sy:.2f}" r="{rr * s:.2f}" fill="#5c2208" '
          f'fill-opacity=".45"/>')
        fx, fy = p(x, y)
        a(f'<circle cx="{fx:.2f}" cy="{fy:.2f}" r="{rr * s:.2f}" fill="url(#fruit)"/>')
        lx, ly = p(x - 0.36 * rr, y - 0.38 * rr)
        a(f'<circle cx="{lx:.2f}" cy="{ly:.2f}" r="{0.27 * rr * s:.2f}" fill="#fff" '
          f'fill-opacity=".5"/>')

    a("</svg>")
    return "\n".join(out)


# (fichier, taille, échelle, coins)
ICONES = [
    ("icon-192.png", 192, 0.80, 114),
    ("icon-512.png", 512, 0.80, 114),
    ("icon-maskable-192.png", 192, 0.70, 0),
    ("icon-maskable-512.png", 512, 0.70, 0),
    ("apple-touch-icon.png", 180, 0.80, 0),
]


def main():
    racine = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    dossier = sys.argv[1] if len(sys.argv) > 1 else os.path.join(racine, "assets", "app")
    os.makedirs(dossier, exist_ok=True)
    rsvg = shutil.which("rsvg-convert")
    for nom, taille, echelle, coins in ICONES:
        source = svg(taille, echelle, coins)
        cible = os.path.join(dossier, nom)
        if rsvg:
            subprocess.run([rsvg, "-w", str(taille), "-h", str(taille), "-o", cible],
                           input=source.encode("utf-8"), check=True)
            print("écrit", cible)
        else:
            with open(cible[:-4] + ".svg", "w", encoding="utf-8") as f:
                f.write(source)
            print("rsvg-convert absent : SVG écrit pour", nom)


if __name__ == "__main__":
    main()
