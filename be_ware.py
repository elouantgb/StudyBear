"""
StudyBear - application de révision (Flask)

Parcours : Niveau -> Matières générales -> Chapitres / Cours détaillés / QCM enchaînés
Lancement : gunicorn be_ware:app
"""
import json
import os
import secrets
from collections import defaultdict
from datetime import date
from pathlib import Path

from flask import Flask, abort, jsonify, redirect, render_template_string, request, session, url_for
from markupsafe import Markup

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
LIMITE_GRATUITE = 10  # activités par jour en version gratuite

CLASSES = ["6e", "5e", "4e", "3e", "2de", "1re", "Terminale"]

MATIERES_ALIAS = {
    "maths": "Maths",
    "mathématiques": "Maths",
    "mathematiques": "Maths",
    "histoire": "Histoire-Géographie",
    "histoire-geo": "Histoire-Géographie",
    "histoire-géographie": "Histoire-Géographie",
    "histoire-geographie": "Histoire-Géographie",
    "géographie": "Histoire-Géographie",
    "geographie": "Histoire-Géographie",
    "svt": "SVT",
    "francais": "Français",
    "français": "Français",
    "philosophie": "Philosophie",
    "philo": "Philosophie",
}

ICONES_MATIERES = {
    "Français": "📚",
    "Maths": "📐",
    "Histoire-Géographie": "🏰",
    "SVT": "🌿",
    "Philosophie": "💭",
}

# ---------------------------------------------------------------------------
# 1. CONTENU : chapitres développés (cours longs, méthode, pièges, QCM + explications)
# ---------------------------------------------------------------------------
MATIERES = {
    "fr_3e_synthese": {
        "matiere": "Français",
        "niveau": "3e",
        "icone": "📚",
        "titre": "Analyse de texte, figures de style et syntaxe au brevet",
        "video": "",
        "resume": "Cours complet pour comprendre un texte littéraire, justifier un procédé et éviter les fautes de syntaxe.",
        "cours": [
            {
                "titre": "1. Lire et situer un texte avant de répondre",
                "texte": (
                    "Ne te précipite jamais sur les questions. Repère d'abord l'auteur, l'époque, le genre "
                    "(roman, théâtre, poésie, discours) et la situation d'énonciation (qui parle, à qui, dans quel but). "
                    "Un même mot n'a pas la même portée dans un pamphlet engagé du XIXe siècle que dans une scène d'exposition."
                ),
                "exemple": "Dans un récit de guerre à la 1re personne, le « je » crée une proximité émotionnelle et limite le savoir au point de vue du narrateur.",
                "piege": "Confondre l'auteur (personne réelle) et le narrateur (voix fictive dans le texte).",
            },
            {
                "titre": "2. Figures de style et effets de sens",
                "texte": (
                    "Une figure de style ne se résume pas à un nom : il faut toujours expliquer l'effet produit. "
                    "La comparaison utilise un outil explicite (comme, tel, semblable à) ; la métaphore rapproche deux réalités sans outil. "
                    "L'hyperbole exagère pour amplifier une émotion ou une critique ; l'anaphore martèle une idée en début de phrase ou de vers."
                ),
                "exemple": "« Tout est brûlé, tout est détruit, tout est perdu » : l'anaphore et l'accumulation traduisent l'effondrement total.",
                "piege": "Dire « c'est une métaphore » sans préciser ce qu'elle valorise, dénonce ou dramatise.",
            },
            {
                "titre": "3. Propositions relatives et accords essentiels",
                "texte": (
                    "La subordonnée relative complète un nom ou un pronom (l'antécédent). Choisis le pronom selon sa fonction : "
                    "« qui » (sujet), « que » (COD), « dont » (complément introduit par « de »), « où » (lieu ou temps). "
                    "Pour les participes passés : avec « être », accord avec le sujet ; avec « avoir », jamais avec le sujet (sauf COD antéposé)."
                ),
                "exemple": "« Le roman dont je t'ai parlé » : on dit « parler de ce roman », donc « dont » est obligatoire.",
                "piege": "Écrire « que » à la place de « dont » dans une relative issue d'un verbe en « de ».",
            },
        ],
        "cartes": [
            ("Quelle différence entre comparaison et métaphore ?", "La comparaison contient un outil explicite (comme, tel...) ; la métaphore rapproche directement."),
            ("Quel pronom relatif remplace « de ce livre » ?", "Dont."),
            ("Règle d'accord du participe passé avec « être » ?", "Il s'accorde en genre et en nombre avec le sujet."),
        ],
        "qcm": [
            {
                "q": "Dans « Le projet dont nous rêvions », pourquoi utilise-t-on « dont » ?",
                "choix": ["Parce que « rêver de » exige un complément en « de »", "Parce que c'est un complément de lieu", "Parce que le verbe est au futur"],
                "bon": 0,
                "explication": "On construit « rêver de quelque chose » : « dont » reprend « de ce projet ».",
            },
            {
                "q": "Quel procédé domine dans « Plus jamais, plus jamais, plus jamais » ?",
                "choix": ["Une litote", "Une anaphore / répétition insistance", "Un oxymore"],
                "bon": 1,
                "explication": "La répétition en tête de segment accentue l'obsession et l'irréversibilité.",
            },
            {
                "q": "Dans « Les lettres qu'elle a écrites », pourquoi « écrites » prend-il -es ?",
                "choix": ["Accord avec le sujet « elle »", "Accord avec le COD « que » (les lettres) placé avant « avoir »", "Accord obligatoire après « avoir »"],
                "bon": 1,
                "explication": "Avec « avoir », le participe passé s'accorde avec le COD s'il est placé avant le verbe.",
            },
            {
                "q": "Quelle erreur faut-il éviter dans un commentaire de texte ?",
                "choix": ["Citer un extrait court", "Paraphraser sans expliquer l'effet du procédé", "Identifier le registre"],
                "bon": 1,
                "explication": "Relever un procédé sans son effet rapporte très peu de points : il faut toujours lier forme et sens.",
            },
        ],
        "quiz": [
            ("Le narrateur est toujours l'auteur du livre.", False),
            ("Une hyperbole sert à exagérer une idée ou un sentiment.", True),
        ],
    },
    "hist_3e_guerres": {
        "matiere": "Histoire-Géographie",
        "niveau": "3e",
        "icone": "🏰",
        "titre": "Les deux guerres mondiales (1914-1918 & 1939-1945)",
        "video": "",
        "resume": "Cours approfondi : guerres totales, régimes totalitaires, génocides, Résistance, Libération et nouvel ordre mondial.",
        "cours": [
            {
                "titre": "1. 1914-1918 : la première guerre totale",
                "texte": (
                    "Après l'attentat de Sarajevo et le jeu des alliances, le conflit s'enlise dans une guerre de positions "
                    "(tranchées, barbelés, gaz, artillerie). C'est une guerre totale : elle mobilise les armées, l'économie, "
                    "la propagande et l'arrière (femmes à l'usine, emprunts, rationnement). Le génocide des Arméniens (1915) "
                    "marque un basculement dramatique. Le traité de Versailles (1919) impose de lourdes réparations à l'Allemagne."
                ),
                "exemple": "Verdun (1916) illustre l'usure extrême : des mois de pilonnage pour quelques kilomètres sans issue décisive.",
                "piege": "Réduire 14-18 aux combats de tranchées en oubliant la mobilisation de l'arrière.",
            },
            {
                "titre": "2. Crise des années 1930 et totalitarismes",
                "texte": (
                    "Le krach de 1929 déclenche une crise économique et sociale mondiale qui fragilise les démocraties. "
                    "Trois régimes totalitaires s'imposent : le fascisme de Mussolini en Italie, le nazisme d'Hitler en Allemagne "
                    "(idéologie raciale, antisémitisme, espace vital) et le stalinisme en URSS (parti unique, terreur, Goulag)."
                ),
                "exemple": "En France, la crise nourrit les ligues d'extrême droite puis mène au Front populaire (1936) pour défendre la République.",
                "piege": "Mettre nazisme et stalinisme sur le même plan idéologique au lieu de distinguer leurs projets tout en notant leurs méthodes totalitaires.",
            },
            {
                "titre": "3. 1939-1945 : guerre d'anéantissement, Vichy et Résistance",
                "texte": (
                    "L'invasion de la Pologne (1er septembre 1939) déclenche le conflit. En France, la défaite de 1940 aboutit "
                    "à l'armistice et au régime de Vichy (Pétain), qui collabore avec l'Allemagne nazie (statut des Juifs, STO). "
                    "Face à cela, la Résistance s'organise : appel du 18 juin de De Gaulle (France libre) et Résistance intérieure "
                    "(unifiée par Jean Moulin au sein du CNR)."
                ),
                "exemple": "Le programme du CNR prépare dès 1943 la reconstruction sociale (Sécurité sociale, droit de vote des femmes en 1944).",
                "piege": "Croire que Vichy « protégeait » la France : le régime a activement participé à la collaboration et à la déportation.",
            },
            {
                "titre": "4. Génocides et monde d'après 1945",
                "texte": (
                    "Les nazis mettent en œuvre l'extermination systématique des Juifs d'Europe (Shoah, environ 6 millions de morts) "
                    "et des Tsiganes, notamment dans les centres d'extermination comme Auschwitz-Birkenau. "
                    "Après les débarquements de 1944 et les capitulations de 1945 (bombes d'Hiroshima et Nagasaki en août), "
                    "l'ONU est créée pour préserver la paix, tandis que s'ouvre la guerre froide entre États-Unis et URSS."
                ),
                "exemple": "La Déclaration universelle des droits de l'homme (1948) et la construction européenne répondent au traumatisme de 1939-1945.",
                "piege": "Confondre camps de concentration (détention, travail forcé) et centres d'extermination (mise à mort industrielle dès l'arrivée).",
            },
        ],
        "cartes": [
            ("Date du début de la Seconde Guerre mondiale en Europe ?", "1er septembre 1939 (invasion de la Pologne)."),
            ("Qu'est-ce que le CNR ?", "Le Conseil national de la Résistance, unifié en 1943."),
            ("Quel traité suit la Première Guerre mondiale ?", "Le traité de Versailles (juin 1919)."),
        ],
        "qcm": [
            {
                "q": "Qu'est-ce qui caractérise une « guerre totale » en 1914-1918 ?",
                "choix": ["Uniquement des combats entre armées professionnelles", "La mobilisation militaire, économique, médiatique et civile", "Une guerre sans pertes humaines"],
                "bon": 1,
                "explication": "L'État mobilise l'industrie, les finances, la propagande et les civils à l'arrière.",
            },
            {
                "q": "Quel rôle joue le régime de Vichy entre 1940 et 1944 ?",
                "choix": ["Il dirige la Résistance depuis Londres", "Il mène une politique de collaboration avec l'Allemagne nazie", "Il reste strictement neutre sans lois antisémites"],
                "bon": 1,
                "explication": "Vichy adopte la collaboration d'État, promulgue des lois antisémites et organise le STO.",
            },
            {
                "q": "Quel événement marque la fin des combats de la Seconde Guerre mondiale en 1945 ?",
                "choix": ["La bataille de Verdun", "Les capitulations de l'Allemagne (mai) puis du Japon (août/septembre)", "Le traité de Rome"],
                "bon": 1,
                "explication": "L'Allemagne capitule en mai 1945, puis le Japon après les bombardements d'Hiroshima et Nagasaki et l'entrée en guerre soviétique.",
            },
            {
                "q": "Quel organisme international est fondé en 1945 pour remplacer la SDN ?",
                "choix": ["L'OTAN", "L'ONU", "L'OCDE"],
                "bon": 1,
                "explication": "L'Organisation des Nations unies vise à maintenir la paix et la coopération internationale.",
            },
        ],
        "quiz": [
            ("La Shoah est l'extermination systématique des Juifs d'Europe par le régime nazi.", True),
            ("Le droit de vote des femmes en France date de 1919.", False),
        ],
    },
    "maths_4e_pythagore": {
        "matiere": "Maths",
        "niveau": "4e",
        "icone": "📐",
        "titre": "Théorème de Pythagore, réciproque et rédaction",
        "video": "",
        "resume": "Cours complet pour calculer une longueur, démontrer qu'un triangle est rectangle ou prouver qu'il ne l'est pas.",
        "cours": [
            {
                "titre": "1. Calculer l'hypoténuse ou un côté",
                "texte": (
                    "Si un triangle est rectangle, le carré de l'hypoténuse (le côté opposé à l'angle droit) "
                    "est égal à la somme des carrés des deux autres côtés. Rédige toujours en 3 étapes : "
                    "énoncé de l'hypothèse, égalité de Pythagore, calcul puis racine carrée."
                ),
                "exemple": "ABC rectangle en A, AB = 6, AC = 8 : BC² = 6² + 8² = 36 + 64 = 100, donc BC = 10.",
                "piege": "Additionner les carrés alors que l'on cherche un côté de l'angle droit (il faut soustraire).",
            },
            {
                "titre": "2. Réciproque et contraposée",
                "texte": (
                    "Pour tester si un triangle est rectangle à partir de ses 3 longueurs, calcule séparément "
                    "le carré du plus grand côté et la somme des carrés des deux autres. S'il y a égalité : triangle rectangle "
                    "(réciproque). S'il n'y a pas égalité : triangle non rectangle (contraposée)."
                ),
                "exemple": "Côtés 5, 12, 13 : 13² = 169 et 5² + 12² = 25 + 144 = 169 -> rectangle.",
                "piege": "Écrire l'égalité avant d'avoir vérifié qu'elle est vraie.",
            },
        ],
        "cartes": [
            ("Comment repérer l'hypoténuse ?", "C'est le côté le plus long, opposé à l'angle droit."),
            ("Que faire si on cherche un côté de l'angle droit ?", "hypoténuse² - autre_côté²."),
        ],
        "qcm": [
            {
                "q": "Dans RST rectangle en S, RS = 9 et ST = 12. Que vaut RT ?",
                "choix": ["15", "21", "10,8"],
                "bon": 0,
                "explication": "RT² = 9² + 12² = 81 + 144 = 225, donc RT = 15.",
            },
            {
                "q": "Dans DEF rectangle en E, DF = 17 et EF = 8. Que vaut DE ?",
                "choix": ["25", "15", "9"],
                "bon": 1,
                "explication": "DE² = 17² - 8² = 289 - 64 = 225, donc DE = 15.",
            },
        ],
        "quiz": [
            ("Un triangle de côtés 3, 4 et 6 est rectangle.", False),
            ("Le théorème de Pythagore ne s'applique qu'aux triangles rectangles.", True),
        ],
    },
    "svt_5e_photosynthese": {
        "matiere": "SVT",
        "niveau": "5e",
        "icone": "🌿",
        "titre": "Nutrition des végétaux chlorophylliens et photosynthèse",
        "video": "",
        "resume": "Comprendre les échanges gazeux, le rôle de la chlorophylle et la fabrication de matière organique.",
        "cours": [
            {
                "titre": "1. Les besoins des plantes vertes",
                "texte": (
                    "Les végétaux chlorophylliens sont autotrophes : ils fabriquent eux-mêmes leur matière organique "
                    "(glucides) à partir d'eau, de sels minéraux, de dioxyde de carbone (CO₂) et d'énergie lumineuse."
                ),
                "exemple": "À la lumière, une plante absorbe du CO₂ et rejette du dioxygène (O₂).",
                "piege": "Oublier que la respiration cellulaire existe aussi chez les plantes.",
            },
        ],
        "cartes": [
            ("Où se trouve la chlorophylle ?", "Dans les chloroplastes des cellules végétales."),
            ("Gaz absorbé pour la photosynthèse ?", "Le dioxyde de carbone (CO₂)."),
        ],
        "qcm": [
            {
                "q": "Quel élément est indispensable à la photosynthèse ?",
                "choix": ["La lumière", "L'obscurité totale", "Le sel"],
                "bon": 0,
                "explication": "L'énergie lumineuse permet la conversion chimique dans les chloroplastes.",
            },
        ],
        "quiz": [
            ("Les champignons font de la photosynthèse.", False),
        ],
    },
    "maths_1re_derivees": {
        "matiere": "Maths",
        "niveau": "1re",
        "icone": "📐",
        "titre": "Dérivation, tangente et variations",
        "video": "",
        "resume": "Nombre dérivé, formules usuelles, équation de tangente et lien avec le sens de variation.",
        "cours": [
            {
                "titre": "1. Nombre dérivé et tangente",
                "texte": (
                    "Le nombre dérivé f'(a) est le coefficient directeur de la tangente à la courbe de f au point d'abscisse a. "
                    "L'équation réduite de cette tangente est y = f'(a)(x - a) + f(a)."
                ),
                "exemple": "Pour f(x) = x², f'(x) = 2x ; en a = 2, f'(2) = 4.",
                "piege": "Confondre f(a) (ordonnée du point) et f'(a) (pente de la tangente).",
            },
        ],
        "cartes": [
            ("Dérivée de x³ ?", "3x²."),
            ("Dérivée d'une constante ?", "0."),
        ],
        "qcm": [
            {
                "q": "Si f(x) = 4x³ - 5x + 1, alors f'(x) vaut :",
                "choix": ["12x² - 5", "4x² - 5", "12x³ - 5"],
                "bon": 0,
                "explication": "La dérivée de x³ est 3x², donc 4 × 3x² = 12x², et la dérivée de -5x est -5.",
            },
        ],
        "quiz": [
            ("Si f'(x) > 0 sur un intervalle, alors f est strictement croissante.", True),
        ],
    },
    "philo_tle_conscience": {
        "matiere": "Philosophie",
        "niveau": "Terminale",
        "icone": "💭",
        "titre": "La conscience, le sujet et l'inconscient",
        "video": "",
        "resume": "Construire une dissertation : Descartes, Husserl, Freud et limites de la maîtrise de soi.",
        "cours": [
            {
                "titre": "1. Conscience de soi et intentionnalité",
                "texte": (
                    "Chez Descartes, le doute méthodique aboutit au cogito (« Je pense, donc je suis »), socle de la certitude. "
                    "Husserl précise que toute conscience est conscience de quelque chose (intentionnalité)."
                ),
                "exemple": "On ne pense pas dans le vide : on perçoit, on craint ou on se souvient d'un objet.",
                "piege": "Réduire l'inconscient freudien à un simple « oubli momentané ».",
            },
        ],
        "cartes": [
            ("Auteur du cogito ?", "Descartes."),
            ("Concept central de la psychanalyse ?", "L'inconscient."),
        ],
        "qcm": [
            {
                "q": "Quelle thèse défend Freud à propos du psychisme ?",
                "choix": ["Le moi est entièrement transparent à lui-même", "Une part déterminante de la vie psychique échappe à la conscience", "La conscience n'existe pas"],
                "bon": 1,
                "explication": "L'inconscient freudien désigne des désirs, conflits et mécanismes refoulés actifs.",
            },
        ],
        "quiz": [
            ("Pour Freud, la conscience suffit à expliquer tous nos actes.", False),
        ],
    },
}


def normaliser_matiere(valeur: str) -> str:
    cle = (valeur or "").strip().lower()
    return MATIERES_ALIAS.get(cle, (valeur or "Autres").strip().title())


def normaliser_qcm_liste(raw_qcm):
    out = []
    for q in raw_qcm or []:
        if isinstance(q, dict):
            out.append({
                "q": q.get("q") or q.get("question") or "",
                "choix": list(q.get("choix") or []),
                "bon": int(q.get("bon", q.get("reponse", 0))),
                "explication": q.get("explication") or "Vérifie la règle du cours correspondant.",
            })
        elif isinstance(q, (list, tuple)) and len(q) >= 3:
            out.append({
                "q": q[0],
                "choix": list(q[1]),
                "bon": int(q[2]),
                "explication": q[3] if len(q) > 3 else "Relis la fiche de cours pour justifier ce choix.",
            })
    return out


def normaliser_cours_liste(raw_cours):
    out = []
    for c in raw_cours or []:
        if isinstance(c, dict):
            out.append({
                "titre": c.get("titre") or "Point de cours",
                "texte": c.get("texte") or "",
                "exemple": c.get("exemple") or "",
                "piege": c.get("piege") or "",
            })
        else:
            out.append({"titre": "Point de cours", "texte": str(c), "exemple": "", "piege": ""})
    return out


def preparer_chapitre(item: dict) -> dict:
    mat = normaliser_matiere(item.get("matiere") or item.get("nom") or "Autres")
    chap = dict(item)
    chap["matiere"] = mat
    chap["nom"] = mat
    chap["niveau"] = str(item.get("niveau") or "3e")
    chap["icone"] = ICONES_MATIERES.get(mat, item.get("icone") or "📘")
    chap["resume"] = item.get("resume") or "Fiche de révision complète."
    chap["cours"] = normaliser_cours_liste(item.get("cours"))
    chap["cartes"] = [tuple(x) for x in (item.get("cartes") or []) if len(x) >= 2]
    chap["qcm"] = normaliser_qcm_liste(item.get("qcm"))
    chap["quiz"] = [tuple(x) for x in (item.get("quiz") or []) if len(x) >= 2]
    chap["video"] = item.get("video") or ""
    return chap


for cle, item in list(MATIERES.items()):
    MATIERES[cle] = preparer_chapitre(item)

contenu_dir = Path(__file__).with_name("contenu")
if contenu_dir.exists():
    for fichier in sorted(contenu_dir.rglob("*.json")):
        try:
            donnees = json.loads(fichier.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(donnees, dict):
            for cle, item in donnees.items():
                if isinstance(item, dict):
                    MATIERES[cle] = preparer_chapitre(item)

# ---------------------------------------------------------------------------
# 2. APPARENCE
# ---------------------------------------------------------------------------
OURS = Markup("""<svg viewBox="0 0 100 100" width="{t}" height="{t}" role="img" aria-label="Ours StudyBear">
<circle cx="24" cy="26" r="17" fill="#8b5a3c"/><circle cx="76" cy="26" r="17" fill="#8b5a3c"/>
<circle cx="24" cy="26" r="8" fill="#f2c4a0"/><circle cx="76" cy="26" r="8" fill="#f2c4a0"/>
<circle cx="50" cy="55" r="38" fill="#a9714b"/><ellipse cx="50" cy="69" rx="20" ry="16" fill="#f6dcc3"/>
<circle cx="35" cy="48" r="5" fill="#2b1d16"/><circle cx="65" cy="48" r="5" fill="#2b1d16"/>
<ellipse cx="50" cy="62" rx="8" ry="5.5" fill="#2b1d16"/>
<path d="M41 73q9 8 18 0" stroke="#2b1d16" stroke-width="3" fill="none" stroke-linecap="round"/></svg>""")

PAGE = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="StudyBear">
<link rel="manifest" href="/manifest.json">
<title>StudyBear</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:ui-rounded,"Avenir Next",system-ui,sans-serif;background:#fff6ec;color:#3b2619}
main{max-width:720px;margin:auto;padding:16px}
header{display:flex;align-items:center;gap:10px}
header a{display:flex;align-items:center;gap:8px;text-decoration:none;color:inherit;font-weight:800;font-size:1.5rem;margin-right:auto}
.puce{display:inline-block;background:#ffe2c2;border-radius:20px;padding:6px 12px;font-size:.85rem;font-weight:700;text-decoration:none;color:inherit}
.carte{display:block;background:#fff;border-radius:22px;padding:20px;margin:14px 0;box-shadow:0 6px 18px #8b5a3c22;text-decoration:none;color:inherit;line-height:1.55}
.encadre{background:#fff6ec;border-left:4px solid #e8793a;padding:10px 14px;border-radius:12px;margin-top:10px;font-size:.95rem}
.piege{background:#fdecea;border-left:4px solid #c8473c;padding:10px 14px;border-radius:12px;margin-top:8px;font-size:.93rem}
button,.bouton{display:block;width:100%;border:0;border-radius:16px;padding:14px;margin:8px 0;font:700 1rem inherit;font-family:inherit;background:#e8793a;color:#fff;text-align:center;text-decoration:none;cursor:pointer}
button.secondaire{background:#ffe2c2;color:#3b2619}
input,select,textarea{width:100%;padding:12px;margin:6px 0 12px;border:2px solid #f0d3b8;border-radius:14px;font:inherit;background:#fff}
button.choix{background:#fff;color:#3b2619;border:2px solid #f0d3b8;text-align:left}
button.juste{background:#3c9d6b;color:#fff;text-align:left}button.faux{background:#c8473c;color:#fff;text-align:left}
nav{display:flex;gap:6px;flex-wrap:wrap}nav button{width:auto;flex:1;background:#ffe2c2;color:#3b2619}
nav button.actif{background:#8b5a3c;color:#fff}
.flash{min-height:180px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:1.25rem;cursor:pointer}
iframe{width:100%;aspect-ratio:16/9;border:0;border-radius:16px}
</style></head><body><main>
<header><a href="/">{{ ours(46) }} StudyBear</a>
<span class="puce" id="reste">{% if premium %}⭐ Illimité{% else %}{{ reste }} essais{% endif %}</span></header>
{{ contenu }}
</main></body></html>"""

ACCUEIL = """<div class="carte" style="text-align:center">{{ ours(125) }}
<h1>StudyBear</h1>
<p>1. Choisis ton niveau · 2. Accède à toutes les matières en général · 3. Cours détaillés &amp; QCM enchaînés.</p></div>
<a class="bouton" href="/orientation">🧭 Mon orientation</a>
<h2>Choisis ton niveau</h2>
{% for n in classes %}
<a class="carte" href="{{ url_for('classe', niveau=n) }}"><b>{{ n }}</b> · <small>Voir toutes les matières</small></a>
{% endfor %}
<a class="bouton" href="/premium">⭐ Passer en illimité</a>"""

CLASSE = """<p><a class="puce" href="/">← Changer de niveau</a></p>
<h2>Niveau {{ niveau }} — Matières en général</h2>
{% for nom_matiere, infos in matieres.items() %}
<a class="carte" href="{{ url_for('niveau_matiere', niveau=niveau, nom_matiere=nom_matiere) }}">
  <b>{{ infos.icone }} {{ nom_matiere }}</b> · <small>{{ infos.nb_chapitres }} chapitre(s) · {{ infos.nb_qcm }} QCM</small>
</a>
{% else %}<div class="carte">🐻 Aucune matière enregistrée pour ce niveau pour l'instant.</div>{% endfor %}"""

NIVEAU_MATIERE = """<p><a class="puce" href="{{ url_for('classe', niveau=niveau) }}">← Matières ({{ niveau }})</a></p>
<h2>{{ icone }} {{ nom_matiere }} · {{ niveau }}</h2>
{% for cle, m in chapitres.items() %}
<a class="carte" href="{{ url_for('matiere', cle=cle) }}">
  <b>{{ m.titre }}</b><br>
  <small>{{ m.resume }} ({{ m.qcm|length }} QCM · {{ m.quiz|length }} quiz)</small>
</a>
{% endfor %}"""

LECON = """<p><a class="puce" href="{{ url_for('niveau_matiere', niveau=m.niveau, nom_matiere=m.matiere) }}">← {{ m.matiere }} ({{ m.niveau }})</a></p>
<h2>{{ m.icone }} {{ m.titre }}</h2>
<p><span class="puce">{{ m.niveau }}</span> <span class="puce">{{ m.matiere }}</span></p>
<p class="carte">{{ m.resume }}</p>
<p>{% for nom, url in liens %}<a class="puce" href="{{ url }}" target="_blank" rel="noopener">🔗 {{ nom }}</a> {% endfor %}</p>
<nav>{% for o in ["Cours","Vidéo","Flashcards","QCM","Quiz","Ajouter QCM"] %}<button data-o="{{ o }}">{{ o }}</button>{% endfor %}</nav>
<div id="zone"></div>
<script>
const M = {{ m|tojson }}, CLE = {{ cle|tojson }}, zone = document.getElementById("zone");
let i = 0, score = 0, serie = 0;

function el(tag, texte, classe, action) {
  const e = document.createElement(tag);
  e.textContent = texte || ""; if (classe) e.className = classe;
  if (action) e.onclick = action;
  zone.appendChild(e); return e;
}
async function essai() {
  const r = await (await fetch("/api/essai", {method: "POST"})).json();
  if (!r.ok) {
    zone.innerHTML = "";
    el("div", "🐻 Tu as utilisé tes essais du jour. Reviens demain ou passe en illimité.", "carte");
    el("a", "⭐ Voir l'offre illimitée", "bouton").href = "/premium";
    return false;
  }
  if (r.reste !== null) document.getElementById("reste").textContent = r.reste + " essais";
  return true;
}
function fin(total, relancer) {
  el("div", "🎉 Série terminée !" + (total ? " Score : " + score + " / " + total : ""), "carte");
  el("button", "QCM suivant sur le même sujet (recommencer)", "", () => { i = 0; score = 0; serie++; relancer(); });
}
const vues = {
  "Cours": () => {
    M.cours.forEach(bloc => {
      const c = el("div", "", "carte");
      const h = document.createElement("h3"); h.textContent = bloc.titre; c.appendChild(h);
      const p = document.createElement("p"); p.textContent = bloc.texte; c.appendChild(p);
      if (bloc.exemple) {
        const ex = document.createElement("div"); ex.className = "encadre";
        ex.textContent = "Exemple : " + bloc.exemple; c.appendChild(ex);
      }
      if (bloc.piege) {
        const pi = document.createElement("div"); pi.className = "piege";
        pi.textContent = "Piège à éviter : " + bloc.piege; c.appendChild(pi);
      }
    });
  },
  "Vidéo": () => {
    if (!M.video) return el("div", "🎬 La vidéo explicative arrive bientôt.", "carte");
    const f = el("iframe"); f.src = M.video; f.allowFullscreen = true;
  },
  "Flashcards": function cartes() {
    zone.innerHTML = "";
    if (!M.cartes.length) return el("div", "Aucune flashcard pour ce chapitre.", "carte");
    if (i >= M.cartes.length) return fin(0, cartes);
    let vue = false;
    const c = el("div", M.cartes[i][0], "carte flash", async () => {
      if (vue) return; vue = true;
      if (await essai()) {
        c.textContent = M.cartes[i][1];
        el("button", "Continuer (carte suivante)", "", () => { i++; cartes(); });
      }
    });
    el("p", "Touche la carte pour voir la réponse.");
  },
  "QCM": function qcm() {
    zone.innerHTML = "";
    if (!M.qcm.length) return el("div", "Aucun QCM pour le moment.", "carte");
    if (i >= M.qcm.length) return fin(M.qcm.length, qcm);
    const q = M.qcm[i];
    el("div", `Série ${serie + 1} · Question ${i + 1} / ${M.qcm.length} (Score : ${score})`, "puce");
    el("div", q.q, "carte");
    let repondu = false;
    const boutons = q.choix.map((c, n) => el("button", c, "choix", async () => {
      if (repondu) return; repondu = true;
      if (!await essai()) return;
      boutons[q.bon].className = "juste";
      if (n === q.bon) { score++; } else { boutons[n].className = "faux"; }
      const exp = el("div", "Explication : " + q.explication, "encadre");
      zone.appendChild(exp);
      el("button", "Continuer — QCM suivant sur le même sujet", "", () => { i++; qcm(); });
      el("button", "Recommencer depuis le début", "secondaire", () => { i = 0; score = 0; qcm(); });
    }));
  },
  "Quiz": function quiz() {
    questions(M.quiz.map(q => [q[0], ["Vrai", "Faux"], q[1] ? 0 : 1, ""]), quiz);
  },
  "Ajouter QCM": () => {
    const form = document.createElement("form");
    form.className = "carte";
    form.innerHTML = `
      <h3>Rajouter un QCM sur ce sujet</h3>
      <label>Question</label>
      <input name="q" required placeholder="Ex. Quelle est la date du traité de Versailles ?">
      <label>Choix 1</label><input name="c0" required>
      <label>Choix 2</label><input name="c1" required>
      <label>Choix 3</label><input name="c2" required>
      <label>Bonne réponse</label>
      <select name="bon"><option value="0">Choix 1</option><option value="1">Choix 2</option><option value="2">Choix 3</option></select>
      <label>Explication</label>
      <textarea name="exp" rows="2" placeholder="Pourquoi cette réponse est juste..."></textarea>
      <button type="submit">Ajouter au chapitre</button>
    `;
    form.onsubmit = async (ev) => {
      ev.preventDefault();
      const fd = new FormData(form);
      const payload = {
        q: fd.get("q"),
        choix: [fd.get("c0"), fd.get("c1"), fd.get("c2")],
        bon: Number(fd.get("bon")),
        explication: fd.get("exp") || "Question ajoutée par l'utilisateur."
      };
      const r = await fetch(`/api/matiere/${encodeURIComponent(CLE)}/qcm`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(payload)
      });
      const data = await r.json();
      if (data.ok) {
        M.qcm.push(payload);
        i = M.qcm.length - 1;
        document.querySelector('nav button[data-o="QCM"]').click();
      }
    };
    zone.appendChild(form);
  }
};
function questions(liste, relancer) {
  zone.innerHTML = "";
  if (i >= liste.length) return fin(liste.length, relancer);
  const [texte, choix, bon] = liste[i];
  el("div", texte, "carte");
  let repondu = false;
  const boutons = choix.map((c, n) => el("button", c, "choix", async () => {
    if (repondu) return; repondu = true;
    if (!await essai()) return;
    boutons[bon].className = "juste";
    if (n === bon) score++; else boutons[n].className = "faux";
    el("button", "Continuer", "", () => { i++; relancer(); });
  }));
}
document.querySelectorAll("nav button").forEach(b => b.onclick = () => {
  document.querySelectorAll("nav button").forEach(x => x.classList.toggle("actif", x === b));
  i = 0; score = 0; zone.innerHTML = ""; vues[b.dataset.o]();
});
document.querySelector("nav button").click();
</script>"""

OFFRE = """<div class="carte" style="text-align:center">{{ ours(100) }}<h2>StudyBear Illimité</h2>
<p>Gratuit : {{ limite }} essais par jour.<br>Illimité : flashcards, QCM et quiz sans limite.</p>
<form method="post"><input type="hidden" name="jeton" value="{{ jeton }}">
<button>Tester le mode illimité</button></form></div>"""

FORMATIONS = [
    ("Licence santé", ["SVT", "Physique-chimie", "Maths"], 14),
    ("Classe prépa scientifique", ["Maths", "Physique-chimie", "NSI", "Sciences de l'ingénieur"], 14),
    ("Classe prépa économique", ["Maths", "SES", "HGGSP"], 13.5),
    ("BUT informatique", ["NSI", "Maths"], 12),
    ("Licence de droit", ["HGGSP", "SES", "HLP"], 11),
    ("Licence de psychologie", ["SVT", "HLP", "SES"], 11),
    ("Licence de langues", ["LLCER", "HLP"], 10.5),
    ("École d'art (sur concours)", ["Arts"], 12),
    ("BUT techniques de commercialisation", ["SES", "Maths", "LLCER"], 11.5),
    ("BTS (nombreux domaines)", [], 10),
]
APRES_3E = [("Seconde générale et technologique", 12), ("Seconde professionnelle", 9), ("CAP", 8)]
SPECIALITES = ["Maths", "Physique-chimie", "SVT", "NSI", "Sciences de l'ingénieur", "SES",
               "HGGSP", "HLP", "LLCER", "Arts"]

ORIENTATION = """<h2>🧭 Mon orientation</h2>
<form method="post" class="carte">
<label>Ma classe</label><select name="classe">
<option value="3e">3e</option><option value="lycee" {% if classe == "lycee" %}selected{% endif %}>Lycée (après le bac)</option></select>
<label>Ma moyenne générale sur 20</label>
<input name="moyenne" type="number" min="0" max="20" step="0.1" required value="{{ moyenne if moyenne is not none }}">
<p>Mes spécialités (lycée)</p>
{% for s in specialites %}<label style="display:block"><input type="checkbox" name="spe" value="{{ s }}" style="width:auto" {% if s in choisies %}checked{% endif %}> {{ s }}</label>{% endfor %}
<button>Voir mes pistes</button></form>
{% for titre, liste in resultats.items() if liste %}<h3>{{ titre }}</h3>
{% for nom, detail in liste %}<div class="carte"><b>{{ nom }}</b><br><small>{{ detail }}</small></div>{% endfor %}{% endfor %}"""


def pistes(classe, moyenne, choisies):
    resultats = {"🟢 Accessible": [], "🟠 Réaliste": [], "🔴 Ambitieux": []}
    options = [(nom, [], repere) for nom, repere in APRES_3E] if classe == "3e" else FORMATIONS
    for nom, utiles, repere in options:
        communes = [s for s in utiles if s in choisies]
        if utiles and not communes:
            continue
        ecart = moyenne - repere
        groupe = "🟢 Accessible" if ecart >= 1.5 else "🟠 Réaliste" if ecart >= -0.5 else "🔴 Ambitieux"
        detail = "Tes spécialités utiles : " + ", ".join(communes) if communes else ""
        resultats[groupe].append((nom, detail))
    return resultats


# ---------------------------------------------------------------------------
# 3. LOGIQUE ET PAGES
# ---------------------------------------------------------------------------
def essais_restants():
    if session.get("jour") != date.today().isoformat():
        session["jour"] = date.today().isoformat()
        session["utilises"] = 0
    return max(0, LIMITE_GRATUITE - session["utilises"])


def ours(taille):
    return Markup(OURS.replace("{t}", str(taille)))


def afficher(modele, **donnees):
    contenu = Markup(render_template_string(modele, ours=ours, **donnees))
    return render_template_string(PAGE, contenu=contenu, ours=ours,
                                  reste=essais_restants(), premium=session.get("premium"))


@app.get("/")
def accueil():
    return afficher(ACCUEIL, classes=CLASSES)


@app.get("/classe/<niveau>")
def classe(niveau):
    if niveau not in CLASSES:
        abort(404)
    groupes = defaultdict(lambda: {"icone": "📘", "nb_chapitres": 0, "nb_qcm": 0})
    for m in MATIERES.values():
        if m["niveau"] == niveau:
            nom = m["matiere"]
            groupes[nom]["icone"] = m["icone"]
            groupes[nom]["nb_chapitres"] += 1
            groupes[nom]["nb_qcm"] += len(m["qcm"])
    ordre = ["Français", "Maths", "Histoire-Géographie", "SVT", "Philosophie"]
    matieres = dict(sorted(groupes.items(), key=lambda x: (0, ordre.index(x[0])) if x[0] in ordre else (1, x[0])))
    return afficher(CLASSE, niveau=niveau, matieres=matieres)


@app.get("/classe/<niveau>/<nom_matiere>")
def niveau_matiere(niveau, nom_matiere):
    if niveau not in CLASSES:
        abort(404)
    cible = normaliser_matiere(nom_matiere)
    chapitres = {k: m for k, m in MATIERES.items() if m["niveau"] == niveau and m["matiere"] == cible}
    return afficher(NIVEAU_MATIERE, niveau=niveau, nom_matiere=cible,
                    icone=ICONES_MATIERES.get(cible, "📘"), chapitres=chapitres)


@app.get("/matiere/<cle>")
def matiere(cle):
    if cle not in MATIERES:
        abort(404)
    m = dict(MATIERES[cle])
    extra = session.get("qcm_ajoutes", {}).get(cle, [])
    m["qcm"] = list(m["qcm"]) + extra
    liens = [("Lumni", "https://www.lumni.fr/")]
    if m["matiere"].startswith("Maths"):
        liens.insert(0, ("Yvan Monka", "https://www.maths-et-tiques.fr/"))
    return afficher(LECON, cle=cle, m=m, liens=liens)


@app.post("/api/matiere/<cle>/qcm")
def ajouter_qcm(cle):
    if cle not in MATIERES:
        abort(404)
    data = request.get_json(silent=True) or {}
    q = (data.get("q") or "").strip()
    choix = [str(x).strip() for x in (data.get("choix") or []) if str(x).strip()]
    if not q or len(choix) < 2:
        return jsonify(ok=False), 400
    bon = int(data.get("bon", 0))
    if not 0 <= bon < len(choix):
        bon = 0
    item = {
        "q": q,
        "choix": choix,
        "bon": bon,
        "explication": (data.get("explication") or "Question ajoutée par l'utilisateur.").strip(),
    }
    ajoutes = session.get("qcm_ajoutes", {})
    ajoutes.setdefault(cle, []).append(item)
    session["qcm_ajoutes"] = ajoutes
    return jsonify(ok=True)


@app.route("/orientation", methods=["GET", "POST"])
def orientation():
    classe, moyenne, choisies, resultats = "3e", None, [], {}
    if request.method == "POST":
        classe = request.form.get("classe", "3e")
        moyenne = request.form.get("moyenne", type=float)
        choisies = request.form.getlist("spe")[:3]
        if moyenne is None or not 0 <= moyenne <= 20:
            abort(400)
        resultats = pistes(classe, moyenne, choisies)
    return afficher(ORIENTATION, classe=classe, moyenne=moyenne, choisies=choisies,
                    specialites=SPECIALITES, resultats=resultats)


@app.post("/api/essai")
def essai():
    if session.get("premium"):
        return jsonify(ok=True, reste=None)
    if essais_restants() == 0:
        return jsonify(ok=False, reste=0)
    session["utilises"] += 1
    return jsonify(ok=True, reste=essais_restants())


@app.route("/manifest.json")
def manifest():
    return jsonify({
        "name": "StudyBear",
        "short_name": "StudyBear",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#fff6ec",
        "theme_color": "#8b5a3c",
    })


@app.route("/premium", methods=["GET", "POST"])
def premium():
    jeton = session.setdefault("jeton", secrets.token_hex(16))
    if request.method == "POST":
        if request.form.get("jeton") != jeton:
            abort(400)
        session["premium"] = True
        return redirect(url_for("accueil"))
    return afficher(OFFRE, limite=LIMITE_GRATUITE, jeton=jeton)


if __name__ == "__main__":
    app.run(port=5000)
