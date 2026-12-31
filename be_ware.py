"""
StudyBear - application de révision (Flask)

Installation :  python3 -m pip install flask
Lancement    :  gunicorn be_ware:app
Puis ouvrir  :  http://127.0.0.1:8000 (ou https://studybear.onrender.com)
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
# 1. CONTENU : matières générales, sous-catégories et niveaux
# ---------------------------------------------------------------------------
MATIERES = {
    "fr_grammaire": {
        "matiere": "Français",
        "sous_categorie": "Grammaire",
        "niveau": "4e",
        "nom": "Français",
        "icone": "✍️",
        "titre": "Les propositions subordonnées relatives",
        "video": "",
        "cours": [
            "La proposition subordonnée relative complète un nom ou un pronom appelé antécédent.",
            "Elle est introduite par un pronom relatif : qui, que, quoi, dont, où, lequel, auquel, duquel…",
            "Astuce : « dont » remplace souvent un groupe en « de » (ex. : le livre dont tu parles = tu parles de ce livre).",
        ],
        "cartes": [
            ("Qu'est-ce que l'antécédent ?", "Le nom ou pronom complété par la subordonnée relative."),
            ("Quel pronom relatif indique le lieu ou le temps ?", "Où."),
            ("Quelle fonction a « qui » dans la relative ?", "Sujet du verbe de la proposition relative."),
        ],
        "qcm": [
            ("Dans « La ville où j'ai grandi », quel est l'antécédent ?", ["j'ai grandi", "La ville", "où"], 1),
            ("Quel pronom complète « le film … tu m'as parlé » ?", ["qui", "dont", "où"], 1),
            ("Dans « L'élève qui écoute comprend », « qui » est…", ["COD", "sujet", "CC de lieu"], 1),
        ],
        "quiz": [
            ("Une subordonnée relative peut être supprimée sans changer le sens de base.", False),
            ("« Lequel » est un pronom relatif composé.", True),
        ],
    },
    "fr_conjugaison": {
        "matiere": "Français",
        "sous_categorie": "Conjugaison",
        "niveau": "5e",
        "nom": "Français",
        "icone": "⏳",
        "titre": "Passé simple et imparfait dans le récit",
        "video": "",
        "cours": [
            "L'imparfait décrit l'arrière-plan, le décor, la durée ou une habitude.",
            "Le passé simple fait avancer l'action principale : événements brefs, soudains ou successifs.",
            "Verbes irréguliers fréquents au passé simple : il vint, il prit, il fit, ils dirent.",
        ],
        "cartes": [
            ("Quel temps pour le décor d'un récit ?", "L'imparfait."),
            ("Quel temps pour une action soudaine ?", "Le passé simple."),
            ("3e personne du singulier de « faire » au passé simple ?", "Il fit."),
        ],
        "qcm": [
            ("« Le vent soufflait, quand soudain la porte … »", ["s'ouvrait", "s'ouvrit", "ouvrira"], 1),
            ("L'imparfait est surtout un temps de…", ["premier plan", "arrière-plan", "hypothèse"], 1),
        ],
        "quiz": [
            ("Le passé simple s'emploie surtout à l'écrit narratif.", True),
            ("« Ils allaient » est au passé simple.", False),
        ],
    },
    "fr_orthographe": {
        "matiere": "Français",
        "sous_categorie": "Orthographe",
        "niveau": "6e",
        "nom": "Français",
        "icone": "🔤",
        "titre": "Homophones grammaticaux & accords du participe passé",
        "video": "",
        "cours": [
            "a / à : on peut tester « avait » pour « a » ; « à » est une préposition.",
            "et / est : on peut tester « et puis » pour « et » ; « était » pour « est ».",
            "Avec « être », le participe passé s'accorde avec le sujet. Avec « avoir », jamais avec le sujet.",
        ],
        "cartes": [
            ("Test pour distinguer « a » et « à » ?", "Remplacer par « avait »."),
            ("Accord avec « être » ?", "Avec le sujet (genre et nombre)."),
            ("« Les lettres qu'elle a écrites » : pourquoi -es ?", "COD « que » (les lettres) placé avant « avoir »."),
        ],
        "qcm": [
            ("« Il … parti tôt ce matin. »", ["a", "à", "as"], 1),
            ("« Elles se sont … dans la cour. »", ["retrouvé", "retrouvées", "retrouvés"], 1),
            ("« Le pain … chaud. »", ["et", "est", "es"], 1),
        ],
        "quiz": [
            ("Avec « avoir », le participe passé s'accorde toujours avec le sujet.", False),
            ("« Ou » sans accent peut se remplacer par « ou bien ».", True),
        ],
    },
    "fr_litterature": {
        "matiere": "Français",
        "sous_categorie": "Littérature",
        "niveau": "3e",
        "nom": "Français",
        "icone": "📖",
        "titre": "Figures de style et registres littéraires",
        "video": "",
        "cours": [
            "Métaphore : comparaison sans outil de comparaison (ex. : « un océan de lumière »).",
            "Hyperbole : exagération pour amplifier une idée ou une émotion.",
            "Registres : lyrique (émotions), tragique (fatalité), comique (rire), satirique (critique moqueuse).",
        ],
        "cartes": [
            ("Différence entre comparaison et métaphore ?", "La comparaison utilise un outil (comme, tel, semblable à)."),
            ("Registre de la satire ?", "La critique moqueuse ou ironique."),
        ],
        "qcm": [
            ("« Je meurs de soif » est une…", ["métaphore", "hyperbole", "litote"], 1),
            ("Le registre lyrique exprime surtout…", ["des lois", "des émotions intimes", "des statistiques"], 1),
        ],
        "quiz": [
            ("L'anaphore répète un mot ou groupe de mots en début de vers ou de phrase.", True),
        ],
    },
    "hist_guerres_mondiales": {
        "matiere": "Histoire-Géographie",
        "sous_categorie": "Guerre mondiale",
        "niveau": "3e",
        "nom": "Histoire-Géographie",
        "icone": "🌍",
        "titre": "Les deux guerres mondiales (1914-1918 & 1939-1945)",
        "video": "",
        "cours": [
            "1914-1918 : guerre totale mobilisant l'arrière, tranchées (Verdun, Somme), traité de Versailles (1919).",
            "Années 1930 : crise de 1929 et montée des totalitarismes (fascisme en Italie, nazisme en Allemagne, stalinisme en URSS).",
            "1939-1945 : invasion de la Pologne, occupation et collaboration (régime de Vichy), Résistance, débarquements de 1944, capitulations de 1945.",
            "Conséquences : création de l'ONU, guerre froide et construction européenne.",
        ],
        "cartes": [
            ("Traité mettant fin à la Première Guerre mondiale avec l'Allemagne ?", "Le traité de Versailles (1919)."),
            ("Date du débarquement de Normandie ?", "6 juin 1944."),
            ("Organisation créée en 1945 pour la paix ?", "L'ONU."),
        ],
        "qcm": [
            ("Quel événement déclenche la Seconde Guerre mondiale en Europe ?", ["L'invasion de la Pologne (1939)", "La bataille de Stalingrad", "Le traité de Versailles"], 0),
            ("Quelle bataille de 1916 symbolise la guerre d'usure ?", ["Verdun", "Midway", "El-Alamein"], 0),
            ("Qu'est-ce que le régime de Vichy ?", ["Un gouvernement de collaboration", "Le gouvernement en exil à Londres", "Un traité de paix"], 0),
            ("Quel organisme remplace la SDN après 1945 ?", ["L'OTAN", "L'ONU", "L'UE"], 1),
        ],
        "quiz": [
            ("La Seconde Guerre mondiale a débuté en 1939.", True),
            ("Le régime de Vichy a combattu aux côtés des Alliés en 1940.", False),
        ],
    },
    "histoire": {
        "matiere": "Histoire-Géographie",
        "sous_categorie": "Révolution & République",
        "niveau": "4e",
        "nom": "Histoire",
        "icone": "🏰",
        "titre": "La Révolution française",
        "video": "",
        "cours": [
            "En 1789, la France traverse une grave crise. Le roi Louis XVI réunit les états généraux.",
            "Le 14 juillet 1789, les Parisiens prennent la Bastille.",
            "Le 26 août 1789 est adoptée la Déclaration des droits de l'homme et du citoyen.",
        ],
        "cartes": [
            ("Date de la prise de la Bastille ?", "Le 14 juillet 1789"),
            ("Quel roi règne en 1789 ?", "Louis XVI"),
            ("Quand la République est-elle proclamée ?", "En septembre 1792"),
        ],
        "qcm": [
            ("Qui est roi en 1789 ?", ["Louis XIV", "Louis XVI", "Napoléon"], 1),
            ("La Déclaration des droits de l'homme date de…", ["1789", "1804", "1715"], 0),
            ("La Bastille était…", ["un palais royal", "une église", "une prison"], 2),
        ],
        "quiz": [("Louis XVI a été guillotiné en 1793.", True), ("La Bastille a été prise en 1792.", False)],
    },
    "maths": {
        "matiere": "Maths",
        "sous_categorie": "Géométrie",
        "niveau": "4e",
        "nom": "Maths",
        "icone": "📐",
        "titre": "Le théorème de Pythagore",
        "video": "",
        "cours": [
            "Dans un triangle rectangle, le carré de l'hypoténuse est égal à la somme des carrés des deux autres côtés.",
            "L'hypoténuse est le côté opposé à l'angle droit : c'est le plus long.",
            "Exemple : avec des côtés de 3 et 4, l'hypoténuse vaut 5, car 9 + 16 = 25.",
        ],
        "cartes": [
            ("Qu'est-ce que l'hypoténuse ?", "Le côté opposé à l'angle droit."),
            ("Formule pour un triangle ABC rectangle en A ?", "BC² = AB² + AC²"),
            ("Racine carrée de 144 ?", "12"),
        ],
        "qcm": [
            ("Côtés de l'angle droit : 6 et 8. Hypoténuse ?", ["10", "14", "48"], 0),
            ("Le théorème s'applique à un triangle…", ["isocèle", "rectangle", "quelconque"], 1),
            ("Hypoténuse 13, un côté 5. L'autre côté ?", ["8", "18", "12"], 2),
        ],
        "quiz": [("L'hypoténuse est le plus petit côté.", False), ("5² + 12² = 13²", True)],
    },
    "derivees": {
        "matiere": "Maths",
        "sous_categorie": "Analyse",
        "niveau": "1re",
        "nom": "Maths",
        "icone": "📈",
        "titre": "La dérivation",
        "video": "",
        "cours": [
            "Le nombre dérivé en a est le coefficient directeur de la tangente en a.",
            "La dérivée de x² est 2x ; celle de x³ est 3x².",
            "Sur un intervalle, si la dérivée est positive, la fonction est croissante.",
        ],
        "cartes": [
            ("Dérivée de x² ?", "2x"),
            ("Dérivée d'une constante ?", "0"),
            ("Dérivée de 5x + 2 ?", "5"),
        ],
        "qcm": [
            ("Dérivée de 3x² ?", ["3x", "6x", "6"], 1),
            ("Dérivée de x³ ?", ["3x²", "x²", "3x"], 0),
            ("f' négative : f est…", ["croissante", "constante", "décroissante"], 2),
        ],
        "quiz": [("La dérivée de 7 vaut 7.", False), ("La dérivée de 4x est 4.", True)],
    },
    "svt": {
        "matiere": "SVT",
        "sous_categorie": "Métabolisme",
        "niveau": "5e",
        "nom": "SVT",
        "icone": "🌿",
        "titre": "La photosynthèse",
        "video": "",
        "cours": [
            "Les plantes vertes fabriquent leur matière organique grâce à la lumière.",
            "Elles absorbent du dioxyde de carbone et de l'eau, et rejettent du dioxygène.",
            "La photosynthèse a lieu dans les chloroplastes, qui contiennent la chlorophylle.",
        ],
        "cartes": [
            ("Quel gaz la photosynthèse consomme-t-elle ?", "Le dioxyde de carbone (CO₂)"),
            ("Quel gaz rejette-t-elle ?", "Le dioxygène (O₂)"),
            ("Où a-t-elle lieu ?", "Dans les chloroplastes"),
        ],
        "qcm": [
            ("La photosynthèse a besoin de…", ["lumière", "obscurité", "sel"], 0),
            ("Le pigment vert s'appelle…", ["l'hémoglobine", "la chlorophylle", "la mélanine"], 1),
            ("Elle produit notamment…", ["de l'azote", "du CO₂", "du dioxygène"], 2),
        ],
        "quiz": [("Les champignons font la photosynthèse.", False), ("Les plantes ont besoin d'eau.", True)],
    },
    "philo": {
        "matiere": "Philosophie",
        "sous_categorie": "Le sujet",
        "niveau": "Terminale",
        "nom": "Philosophie",
        "icone": "💭",
        "titre": "La conscience",
        "video": "",
        "cours": [
            "La conscience est la capacité de se représenter soi-même et le monde.",
            "Descartes : « Je pense, donc je suis. »",
            "Freud soutient qu'une partie de la vie psychique est inconsciente.",
        ],
        "cartes": [
            ("Qui a écrit « Je pense, donc je suis » ?", "Descartes"),
            ("Quel auteur a théorisé l'inconscient en psychanalyse ?", "Freud"),
        ],
        "qcm": [
            ("Le cogito est associé à…", ["Platon", "Descartes", "Nietzsche"], 1),
            ("La psychanalyse est fondée par…", ["Freud", "Kant", "Hume"], 0),
        ],
        "quiz": [("Pour Freud, nous avons conscience de tout.", False)],
    },
}


def normaliser_matiere(valeur: str) -> str:
    cle = (valeur or "").strip().lower()
    return MATIERES_ALIAS.get(cle, (valeur or "Autres").strip().title())


# Chargement des chapitres JSON dans contenu/ (racine ou sous-dossiers)
contenu_dir = Path(__file__).with_name("contenu")
if contenu_dir.exists():
    for fichier in sorted(contenu_dir.rglob("*.json")):
        try:
            donnees = json.loads(fichier.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(donnees, dict):
            for cle, item in donnees.items():
                if not isinstance(item, dict):
                    continue
                mat = normaliser_matiere(item.get("matiere") or item.get("nom") or fichier.stem)
                item.setdefault("matiere", mat)
                item.setdefault("nom", mat)
                item.setdefault("sous_categorie", item.get("categorie") or "Général")
                item.setdefault("niveau", "Tous")
                item.setdefault("icone", ICONES_MATIERES.get(mat, "📘"))
                item.setdefault("video", "")
                item.setdefault("cours", [])
                item.setdefault("cartes", [])
                item.setdefault("qcm", [])
                item.setdefault("quiz", [])
                MATIERES[cle] = item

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
main{max-width:680px;margin:auto;padding:16px}
header{display:flex;align-items:center;gap:10px}
header a{display:flex;align-items:center;gap:8px;text-decoration:none;color:inherit;font-weight:800;font-size:1.5rem;margin-right:auto}
.puce{display:inline-block;background:#ffe2c2;border-radius:20px;padding:6px 12px;font-size:.85rem;font-weight:700;text-decoration:none;color:inherit}
.puce.actif{background:#8b5a3c;color:#fff}
.souscats{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 14px}
.carte{display:block;background:#fff;border-radius:22px;padding:20px;margin:14px 0;box-shadow:0 6px 18px #8b5a3c22;text-decoration:none;color:inherit;line-height:1.5}
button,.bouton{display:block;width:100%;border:0;border-radius:16px;padding:14px;margin:8px 0;font:700 1rem inherit;font-family:inherit;background:#e8793a;color:#fff;text-align:center;text-decoration:none;cursor:pointer}
input,select{width:100%;padding:12px;margin:6px 0 12px;border:2px solid #f0d3b8;border-radius:14px;font:inherit;background:#fff}
button.choix{background:#fff;color:#3b2619;border:2px solid #f0d3b8}
button.juste{background:#3c9d6b;color:#fff}button.faux{background:#c8473c;color:#fff}
nav{display:flex;gap:6px;flex-wrap:wrap}nav button{width:auto;flex:1;background:#ffe2c2;color:#3b2619}
nav button.actif{background:#8b5a3c;color:#fff}
.flash{min-height:180px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:1.3rem;cursor:pointer}
iframe{width:100%;aspect-ratio:16/9;border:0;border-radius:16px}
</style></head><body><main>
<header><a href="/">{{ ours(46) }} StudyBear</a>
<span class="puce" id="reste">{% if premium %}⭐ Illimité{% else %}{{ reste }} essais{% endif %}</span></header>
{{ contenu }}
</main></body></html>"""

ACCUEIL = """<div class="carte" style="text-align:center">{{ ours(130) }}
<h1>Révise avec StudyBear</h1><p>Toutes les matières regroupées, avec leurs sous-catégories et niveaux.</p></div>
<a class="bouton" href="/orientation">🧭 Mon orientation</a>
<h2>Matières (tous niveaux)</h2>
{% for matiere, infos in matieres.items() %}
<a class="carte" href="{{ url_for('matiere_vue', nom_matiere=matiere) }}">
  <b>{{ infos.icone }} {{ matiere }}</b> · <small>{{ infos.nb_chapitres }} chapitres · {{ infos.nb_qcm }} QCM</small><br>
  <small>Sous-catégories : {{ infos.sous_categories|join(", ") }}</small>
</a>
{% endfor %}
<a class="bouton" href="/premium">⭐ Passer en illimité</a>"""

MATIERE_PAGE = """<p><a class="puce" href="/">← Toutes les matières</a></p>
<h2>{{ icone }} {{ nom_matiere }}</h2>
<form method="get" class="carte" style="padding:14px">
  <label>Filtrer par niveau</label>
  <select name="niveau" onchange="this.form.submit()">
    <option value="">Tous les niveaux</option>
    {% for n in niveaux_dispos %}
      <option value="{{ n }}" {% if niveau == n %}selected{% endif %}>{{ n }}</option>
    {% endfor %}
  </select>
  {% if sous_categorie %}<input type="hidden" name="sous_categorie" value="{{ sous_categorie }}">{% endif %}
</form>
<div class="souscats">
  <a class="puce {% if not sous_categorie %}actif{% endif %}" href="{{ url_for('matiere_vue', nom_matiere=nom_matiere, niveau=niveau or None) }}">Toutes</a>
  {% for sc in sous_categories %}
    <a class="puce {% if sous_categorie == sc %}actif{% endif %}" href="{{ url_for('matiere_vue', nom_matiere=nom_matiere, sous_categorie=sc, niveau=niveau or None) }}">{{ sc }}</a>
  {% endfor %}
</div>
{% for cle, m in chapitres.items() %}
<a class="carte" href="{{ url_for('matiere', cle=cle) }}">
  <b>{{ m.icone }} {{ m.sous_categorie }}</b> <span class="puce">{{ m.niveau }}</span><br>
  {{ m.titre }} · <small>{{ m.qcm|length }} QCM · {{ m.quiz|length }} quiz</small>
</a>
{% else %}<div class="carte">🐻 Aucun chapitre pour ce filtre.</div>{% endfor %}"""

LECON = """<p><a class="puce" href="{{ url_for('matiere_vue', nom_matiere=m.matiere) }}">← {{ m.matiere }}</a></p>
<h2>{{ m.icone }} {{ m.titre }}</h2>
<p><span class="puce">{{ m.matiere }}</span> <span class="puce">{{ m.sous_categorie }}</span> <span class="puce">{{ m.niveau }}</span></p>
<p>{% for nom, url in liens %}<a class="puce" href="{{ url }}" target="_blank" rel="noopener">🔗 {{ nom }}</a> {% endfor %}</p>
<nav>{% for o in ["Cours","Vidéo","Flashcards","QCM","Quiz"] %}<button data-o="{{ o }}">{{ o }}</button>{% endfor %}</nav>
<div id="zone"></div>
<script>
const M = {{ m|tojson }}, zone = document.getElementById("zone");
let i = 0, score = 0;

function el(tag, texte, classe, action) {
  const e = document.createElement(tag);
  e.textContent = texte || ""; if (classe) e.className = classe;
  if (action) e.onclick = action;
  zone.appendChild(e); return e;
}
async function essai() {
  const r = await (await fetch("/api/essai", {method: "POST"})).json();
  if (!r.ok) { zone.innerHTML = ""; el("div", "🐻 Tu as utilisé tes essais du jour. Reviens demain ou passe en illimité.", "carte");
    el("a", "⭐ Voir l'offre illimitée", "bouton").href = "/premium"; return false; }
  if (r.reste !== null) document.getElementById("reste").textContent = r.reste + " essais";
  return true;
}
function fin(total, relancer) {
  el("div", "🎉 Terminé !" + (total ? " Score : " + score + " / " + total : ""), "carte");
  el("button", "Recommencer", "", () => { i = 0; score = 0; relancer(); });
}
const vues = {
  "Cours": () => M.cours.forEach(p => el("div", p, "carte")),
  "Vidéo": () => {
    if (!M.video) return el("div", "🎬 La vidéo explicative arrive bientôt.", "carte");
    const f = el("iframe"); f.src = M.video; f.allowFullscreen = true;
  },
  "Flashcards": function cartes() {
    zone.innerHTML = "";
    if (i >= M.cartes.length) return fin(0, cartes);
    let vue = false;
    const c = el("div", M.cartes[i][0], "carte flash", async () => {
      if (vue) return; vue = true;
      if (await essai()) { c.textContent = M.cartes[i][1];
        el("button", "Carte suivante", "", () => { i++; cartes(); }); }
    });
    el("p", "Touche la carte pour voir la réponse.");
  },
  "QCM": function qcm() {
    questions(M.qcm.map(q => [q[0], q[1], q[2]]), qcm);
  },
  "Quiz": function quiz() {
    questions(M.quiz.map(q => [q[0], ["Vrai", "Faux"], q[1] ? 0 : 1]), quiz);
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
<p><small>Démonstration : aucun paiement n'est demandé.</small></p>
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
{% for nom, detail in liste %}<div class="carte"><b>{{ nom }}</b><br><small>{{ detail }}</small></div>{% endfor %}{% endfor %}
<p><small>Repères indicatifs uniquement. Vérifie sur parcoursup.gouv.fr ou onisep.fr.</small></p>"""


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


def regrouper_matieres():
    groupes = defaultdict(lambda: {"icone": "📘", "nb_chapitres": 0, "nb_qcm": 0, "sous_categories": []})
    for m in MATIERES.values():
        nom = normaliser_matiere(m.get("matiere") or m.get("nom") or "Autres")
        g = groupes[nom]
        g["icone"] = ICONES_MATIERES.get(nom, m.get("icone", "📘"))
        g["nb_chapitres"] += 1
        g["nb_qcm"] += len(m.get("qcm", []))
        sc = m.get("sous_categorie") or "Général"
        if sc not in g["sous_categories"]:
            g["sous_categories"].append(sc)
    ordre = ["Français", "Maths", "Histoire-Géographie", "SVT", "Philosophie"]
    return dict(sorted(groupes.items(), key=lambda x: (0, ordre.index(x[0])) if x[0] in ordre else (1, x[0])))


@app.get("/")
def accueil():
    return afficher(ACCUEIL, matieres=regrouper_matieres())


@app.get("/matiere-groupe/<nom_matiere>")
def matiere_vue(nom_matiere):
    cible = normaliser_matiere(nom_matiere)
    niveau = request.args.get("niveau", "").strip()
    sous_cat = request.args.get("sous_categorie", "").strip()
    items_matiere = {
        k: m for k, m in MATIERES.items()
        if normaliser_matiere(m.get("matiere") or m.get("nom") or "Autres") == cible
    }
    if not items_matiere:
        abort(404)
    sous_categories = sorted({m.get("sous_categorie") or "Général" for m in items_matiere.values()})
    niveaux_dispos = [n for n in CLASSES if any(m.get("niveau") == n for m in items_matiere.values())]
    chapitres = {
        k: m for k, m in items_matiere.items()
        if (not niveau or m.get("niveau") == niveau)
        and (not sous_cat or (m.get("sous_categorie") or "Général") == sous_cat)
    }
    return afficher(
        MATIERE_PAGE,
        nom_matiere=cible,
        icone=ICONES_MATIERES.get(cible, "📘"),
        chapitres=chapitres,
        sous_categories=sous_categories,
        niveaux_dispos=niveaux_dispos,
        niveau=niveau,
        sous_categorie=sous_cat,
    )


@app.get("/classe/<niveau>")
def classe(niveau):
    if niveau not in CLASSES:
        abort(404)
    return redirect(url_for("accueil"))


@app.get("/matiere/<cle>")
def matiere(cle):
    if cle not in MATIERES:
        abort(404)
    m = dict(MATIERES[cle])
    m["matiere"] = normaliser_matiere(m.get("matiere") or m.get("nom") or "Autres")
    liens = [("Lumni", "https://www.lumni.fr/")]
    if m["matiere"].startswith("Maths"):
        liens.insert(0, ("Yvan Monka", "https://www.maths-et-tiques.fr/"))
    return afficher(LECON, m=m, liens=liens)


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
