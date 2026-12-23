# -*- coding: utf-8 -*-
"""
Gabarits du lecteur de chapitres à 3 volets (pages de cours du site).

Ce module ne fait qu'une chose : écrire, à partir de données déjà prêtes,
le texte exact des pages Quarto du lecteur. Il ne lit ni n'écrit aucun
fichier lui-même ; generer_lecteur.py s'en charge.

    page_chapitre(...)  -> cours/<cours>/chapitres/<slug>.qmd
    page_accueil(...)   -> cours/<cours>/index.qmd

Reconstruit le 11/10/2026 à partir des 399 pages produites en septembre
par l'ancien script ; refondu le 28/10/2026 (voir « Ce qui a changé »).

Ce qui a changé le 28/10/2026 (analyse du site du même jour) :
- chaque chapitre a son propre <title> (« Titre (Cours) – Jaouad Madkour »)
  et sa propre description, au lieu du titre du cours et du sous-titre ;
- chaque page a un seul <h1>, visible : le titre du chapitre, surmonté du
  nom du cours et du numéro du chapitre. Les sections passent en <h2>, les
  sous-sections en <h3> (voir normaliser.py) ;
- le bloc-titre de Quarto n'est plus produit (en-tête « pagetitle » au lieu
  de « title ») ;
- sur téléphone, le sommaire est replié, les ressources du chapitre sont
  juste sous le titre, et le panneau de droite est masqué (le même contenu
  existe sous forme de puces, `jm-ressources-mobile`) ;
- le contenu du chapitre est encadré par deux commentaires HTML
  (normaliser.MARQUE_DEBUT / MARQUE_FIN) pour être retrouvé tel quel.

Choix figés, à ne pas changer sans raison :
- le volet gauche ne numérote pas les chapitres (demande du 25/09/2026) ;
- les titres de chapitre sont échappés pour le HTML (html.escape), le
  titre du cours ne l'est pas (il ne contient jamais < ni &) ;
- dans les titres (de chapitre, du contenu, des encadrés), l'espace avant ? ! ; : est
  insécable (normaliser.insecables), pour que le signe ne passe jamais seul
  à la ligne (demande du 19/11/2026) ;
- une ressource absente reste visible, grisée (« — Diapositives »), pour
  que l'étudiant sache qu'elle viendra (sur téléphone, les puces ne
  montrent que les ressources présentes).
"""

import html

from normaliser import MARQUE_DEBUT, MARQUE_FIN, insecables, insecables_titres

INCLUDES_CHAPITRE = ("../../../_includes/masquer-titre.html",
                     "../../../_includes/lecteur.html")
INCLUDES_ACCUEIL = ("../../_includes/masquer-titre.html",
                    "../../_includes/lecteur.html")

# (clé, libellé, chemin relatif depuis chapitres/, gabarit du nom de fichier)
RESSOURCES = (
    ("slides", "Diapositives", "../slides/{slug}.pdf"),
    ("poly", "Polycopié du chapitre", "../ressources/{slug}-poly.pdf"),
    ("exercices", "Exercices corrigés", "../ressources/{slug}-exercices-corriges.pdf"),
    ("outil", "Application interactive", "../outils/{slug}.html"),
)

PARAGRAPHE_ACCUEIL = (
    "Chaque chapitre du sommaire, à gauche, ouvre sa page de lecture : le "
    "contenu détaillé au centre, les diapositives, le polycopié, les "
    "exercices corrigés, l'application interactive et la vidéo dans le "
    "panneau de droite."
)

# Cours découpés en chapitres et sections (cours/parties.yml) : le sommaire
# regroupe les sections sous le titre de leur chapitre, et les libellés
# parlent de « section ».
PARAGRAPHE_ACCUEIL_SECTIONS = (
    "Chaque section du sommaire, à gauche, ouvre sa page de lecture : le "
    "contenu détaillé au centre, les diapositives, les polycopiés de la "
    "section et du chapitre, les exercices corrigés et la vidéo dans le "
    "panneau de droite."
)


def _unite(parties):
    return "section" if parties else "chapitre"

# Bloc-titre de la page d'accueil d'un cours (écrit juste après le sommaire).
DEBUT_ENTETE_ACCUEIL = '<header class="jm-entete-chapitre">'

# Script placé juste après le sommaire : replié sur téléphone, toujours
# ouvert sur ordinateur (le sommaire y est un panneau fixe, pas un menu).
SCRIPT_SOMMAIRE = (
    '<script>(function(){var d=document.currentScript.previousElementSibling,'
    'm=window.matchMedia("(max-width:991px)");if(!d)return;'
    'if(m.matches)d.removeAttribute("open");'
    'd.addEventListener("toggle",function(){if(!m.matches&&!d.open)d.open=true;});'
    '})();</script>'
)


def _yaml(texte):
    """Chaîne YAML entre guillemets doubles."""
    return '"%s"' % texte.replace("\\", "\\\\").replace('"', '\\"')


def _esc(texte):
    return insecables(html.escape(texte, quote=True))


def entete(titre_page, includes, description=None):
    # « pagetitle » et non « title » : Quarto ne produit alors aucun bloc-titre
    # (donc aucun second <h1>), mais écrit le même <title> et les mêmes balises
    # de partage ; l'unique <h1> de la page est celui du gabarit.
    lignes = ["---", "pagetitle: " + _yaml(titre_page)]
    if description:
        lignes.append("description: " + _yaml(description))
    lignes += ["sidebar: false", "toc: false",
               "page-layout: full", "include-in-header:"]
    lignes += ["  - " + i for i in includes]
    lignes.append("---")
    return "\n".join(lignes) + "\n"


def nav_gauche(titre_cours, chapitres, actif, depuis_chapitre, parties=None):
    """Sommaire du cours. `actif` : slug du chapitre courant, ou None pour
    la page d'accueil. `chapitres` : liste ordonnée de (slug, titre).
    `parties` : liste de dict {numero, titre, poly, sections} (cours/parties.yml),
    ou None ; les sections y sont regroupées sous le titre de leur chapitre,
    sans numéro (demande du 25/09/2026)."""
    if depuis_chapitre:
        accueil = '<li><a class="jm-accueil" href="../index.qmd">Présentation du cours</a></li>'
        prefixe = ""
    else:
        accueil = '<li><a class="jm-accueil jm-actif" href="index.qmd">Présentation du cours</a></li>'
        prefixe = "chapitres/"
    L = ['<details class="jm-sommaire" open>',
         '<summary class="jm-lecteur-titre-cours">%s</summary>' % titre_cours,
         "<ul>", accueil]
    def lien(slug, titre):
        cls = "jm-actif" if slug == actif else ""
        return ('<li><a class="%s" href="%s%s.qmd">%s</a></li>'
                % (cls, prefixe, slug, _esc(titre)))
    titres = dict(chapitres)
    groupees = {s for p in (parties or []) for s in p["sections"]}
    for slug, titre in chapitres:
        if slug not in groupees:
            L.append(lien(slug, titre))
    for p in parties or []:
        ouvert = " jm-partie-active" if actif in p["sections"] else ""
        L.append('<li class="jm-partie%s"><span class="jm-partie-titre">%s</span>' % (ouvert, _esc(p["titre"])))
        L.append('<ul>')
        L += [lien(s, titres[s]) for s in p["sections"]]
        L.append('</ul></li>')
    L += ["</ul>", "</details>", SCRIPT_SOMMAIRE]
    return "\n".join(L)


def nav_bas(chapitres, i, parties=None):
    """Liens précédent / suivant sous le contenu du chapitre i."""
    prec, suiv = ("Section précédente", "Section suivante") if parties else ("Chapitre précédent", "Chapitre suivant")
    L = ['<div class="jm-lecteur-nav">']
    if i == 0:
        L.append('<a href="../index.qmd">&larr; Présentation du cours</a>')
    else:
        slug, titre = chapitres[i - 1]
        L.append('<a href="%s.qmd">&larr; %s'
                 '<span class="jm-nav-label">%s</span></a>' % (slug, prec, _esc(titre)))
    if i < len(chapitres) - 1:
        slug, titre = chapitres[i + 1]
        L.append('<a class="jm-nav-suivant" href="%s.qmd">%s &rarr;'
                 '<span class="jm-nav-label">%s</span></a>' % (slug, suiv, _esc(titre)))
    L.append("</div>")
    return "\n".join(L)


def entete_chapitre(titre_cours, titre, etiquette):
    """Bloc-titre visible d'un chapitre : le seul <h1> de la page."""
    attr = ' data-etiquette="%s"' % _esc(etiquette) if etiquette else ""
    suite = "&nbsp;· %s" % _esc(etiquette) if etiquette else ""
    return "\n".join([
        '<header class="jm-entete-chapitre"%s>' % attr,
        '<p class="jm-surtitre"><a href="../index.qmd">%s</a>%s</p>' % (titre_cours, suite),
        '<h1 class="jm-titre-chapitre">%s</h1>' % _esc(titre),
        "</header>",
    ])


def entete_accueil(titre_cours):
    """Bloc-titre visible de la page d'accueil d'un cours."""
    return "\n".join([
        DEBUT_ENTETE_ACCUEIL,
        '<h1 class="jm-titre-chapitre">%s</h1>' % titre_cours,
        "</header>",
    ])


def _ressources(parties, poly_chapitre):
    """(clé, libellé, gabarit) des ressources d'une page : pour un cours en
    sections, le polycopié est celui « de la section », suivi de celui du
    chapitre (`poly_chapitre` : nom du fichier sans « -poly.pdf »)."""
    if not parties:
        return list(RESSOURCES)
    out = []
    for cle, libelle, gabarit in RESSOURCES:
        if cle == "poly":
            out.append((cle, "Polycopié de la section", gabarit))
            if poly_chapitre:
                out.append(("poly-chapitre", "Polycopié du chapitre", "../ressources/%s-poly.pdf" % poly_chapitre))
        else:
            out.append((cle, libelle, gabarit))
    return out


def _videos(video):
    """Liens vidéo d'un chapitre : liste de (libellé, adresse).

    `video` : None, une adresse, ou une liste de {"titre": …, "url": …}
    (un chapitre peut avoir plusieurs vidéos)."""
    if not video:
        return []
    if isinstance(video, str):
        return [("Vidéo", video)]
    return [("Vidéo : %s" % v["titre"] if v.get("titre") else "Vidéo", v["url"]) for v in video]


def ressources_mobiles(slug, disponibles, video=None, parties=None, poly_chapitre=None):
    """Puces de ressources, sous le titre ; affichées sur téléphone seulement."""
    L = ['<nav class="jm-ressources-mobile" aria-label="%s">'
         % ("Ressources de la section" if parties else "Ressources du chapitre")]
    for cle, libelle, gabarit in _ressources(parties, poly_chapitre):
        if cle in disponibles:
            L.append('<a class="jm-ressource" href="%s">%s</a>'
                     % (gabarit.format(slug=slug), libelle))
    for libelle, url in _videos(video):
        L.append('<a class="jm-ressource" href="%s">%s</a>' % (_esc(url), _esc(libelle)))
    L.append("</nav>")
    return "\n".join(L)


def volet_droit(slug, disponibles, video=None, parties=None, poly_chapitre=None):
    """`disponibles` : ensemble des clés de RESSOURCES présentes sur le
    disque. `video` : vidéo(s) du chapitre, ou None (voir _videos)."""
    L = ['<div class="jm-lecteur-droite">',
         "<h2>Ressources de la section</h2>" if parties else "<h2>Ressources du chapitre</h2>", "<ul>"]
    for cle, libelle, gabarit in _ressources(parties, poly_chapitre):
        if cle in disponibles:
            L.append('<li><a class="jm-ressource" href="%s">%s</a></li>'
                     % (gabarit.format(slug=slug), libelle))
        else:
            L.append('<li><span class="jm-indisponible">— %s</span></li>' % libelle)
    for libelle, url in _videos(video):
        L.append('<li><a class="jm-ressource" href="%s">%s</a></li>' % (_esc(url), _esc(libelle)))
    if not video:
        L.append('<li><span class="jm-indisponible">— Vidéo</span></li>')
    L.append('<li><span class="jm-reserve">QCM (bientôt)</span></li>')
    L.append("</ul>")
    L.append("</div>")
    return "\n".join(L)


def page_chapitre(titre_cours, chapitres, i, fragment, disponibles, video=None,
                  etiquette=None, description=None, parties=None, poly_chapitre=None):
    """Texte complet de cours/<cours>/chapitres/<slug>.qmd.

    `fragment` : contenu HTML du chapitre, normalisé (voir normaliser.py),
    sans marques ; il commence par un saut de ligne et se termine par un.
    `etiquette` : « Chapitre 14 », « Annexe A », « Introduction »."""
    slug, titre = chapitres[i]
    return (
        entete("%s (%s)" % (titre, titre_cours), INCLUDES_CHAPITRE, description)
        + "\n```{=html}\n"
        + '<div class="jm-lecteur">\n'
        + '<div class="jm-lecteur-gauche">\n'
        + nav_gauche(titre_cours, chapitres, slug, True, parties) + "\n"
        + "</div>\n"
        + '<div class="jm-lecteur-centre">\n'
        + entete_chapitre(titre_cours, titre, etiquette) + "\n"
        + ressources_mobiles(slug, disponibles, video, parties, poly_chapitre) + "\n"
        + MARQUE_DEBUT + "\n"
        + insecables_titres(fragment) + "\n"
        + MARQUE_FIN + "\n"
        + nav_bas(chapitres, i, parties) + "\n"
        + "</div>\n"
        + volet_droit(slug, disponibles, video, parties, poly_chapitre) + "\n"
        + "</div>\n"
        + "```\n"
    )


def page_accueil(titre_cours, chapitres, presentation, description=None, parties=None):
    """Texte complet de cours/<cours>/index.qmd.

    `presentation` : le Markdown de présentation du cours (paragraphes
    d'introduction et section « Syllabus »), sans le paragraphe final
    standard, qui est ajouté ici."""
    corps = presentation.strip("\n") + "\n\n" + (PARAGRAPHE_ACCUEIL_SECTIONS if parties else PARAGRAPHE_ACCUEIL) + "\n"
    return (
        entete(titre_cours, INCLUDES_ACCUEIL, description)
        + "\n:::: {.jm-lecteur .jm-lecteur-accueil}\n"
        + "::: {.jm-lecteur-gauche}\n"
        + "```{=html}\n"
        + nav_gauche(titre_cours, chapitres, None, False, parties) + "\n"
        + "```\n"
        + ":::\n"
        + "::: {.jm-lecteur-centre}\n"
        + "```{=html}\n"
        + entete_accueil(titre_cours) + "\n"
        + "```\n\n"
        + corps
        + ":::\n"
        + "::::\n"
    )
