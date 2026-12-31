"""
StudyBear - Application de révision (Flask)

Parcours : Niveau -> Matières générales -> Sujets / Chapitres
- Cours structurés (définition, exemples, pièges)
- 30 flashcards par sujet
- 10+ QCM par sujet avec bouton "Continuer — QCM suivant sur le même sujet", score & série
- 10+ Quiz Vrai/Faux par sujet
- Ajout de QCM (persistant en session + fichier JSON local si accessible)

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
true, false = True, False

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
LIMITE_GRATUITE = 10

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

MATIERES = {
    "hist_3e_ww1": {
        "matiere": "Histoire-Géographie",
        "niveau": "3e",
        "icone": "🪖",
        "titre": "La Première Guerre mondiale (1914–1918)",
        "resume": "Guerre de mouvement, tranchées, guerre totale, génocide des Arméniens, révolutions russes et traité de Versailles.",
        "video": "",
        "cours": [
            {
                "titre": "1. Origines et entrée en guerre (été 1914)",
                "texte": "Les tensions impérialistes, le nationalisme et le système d'alliances (Triple-Entente et Triple-Alliance) transforment l'attentat de Sarajevo (28 juin 1914) en conflit européen puis mondial. Après l'échec du plan Schlieffen à la Marne (septembre 1914), le front occidental se fige.",
                "exemple": "La bataille de la Marne (septembre 1914) stoppe l'avancée allemande vers Paris et ouvre l'ère des tranchées.",
                "piege": "Croire que l'attentat de Sarajevo est la seule cause : il est l'étincelle, pas le fond du problème."
            },
            {
                "titre": "2. Guerre d'usure et guerre totale",
                "texte": "De 1915 à 1917, l'artillerie, les gaz, les mitrailleuses et les chars provoquent des pertes massives (Verdun, Somme). C'est une guerre totale : mobilisation militaire, reconversion industrielle, emprunts, censure, propagande et travail des femmes à l'arrière ('munettes').",
                "exemple": "À Verdun (février–décembre 1916), plus de 700 000 soldats sont tués, blessés ou disparus pour un gain territorial minime.",
                "piege": "Oublier l'arrière : la guerre totale concerne aussi les civils, l'économie et l'information."
            },
            {
                "titre": "3. Ruptures de 1917 et sortie de guerre",
                "texte": "L'épuisement des sociétés déclenche des mutineries en 1917, les révolutions russes (février et octobre 1917, traité de Brest-Litovsk) et l'entrée en guerre des États-Unis (avril 1917). Le 11 novembre 1918, l'armistice met fin aux combats.",
                "exemple": "Le retrait de la Russie bolchevique est compensé par l'arrivée des troupes et des ressources américaines.",
                "piege": "Confondre l'armistice (11 novembre 1918) et le traité de paix (Versailles, 28 juin 1919)."
            },
            {
                "titre": "4. Génocide des Arméniens et bilan humain",
                "texte": "Dans l'Empire ottoman, le gouvernement Jeunes-Turcs organise en 1915–1916 la déportation et l'extermination de plus d'un million d'Arméniens. Le bilan mondial dépasse 18 millions de morts, redessinant l'Europe et le Proche-Orient.",
                "exemple": "Le traité de Versailles impose à l'Allemagne la perte de l'Alsace-Lorraine, des réparations financières et la responsabilité morale du conflit.",
                "piege": "Minimiser le génocide arménien comme un simple 'dommage collatéral' de guerre."
            }
        ],
        "cartes": [
            [
                "Date de l'attentat de Sarajevo ?",
                "28 juin 1914."
            ],
            [
                "Bataille qui stoppe l'avancée allemande en 1914 ?",
                "La bataille de la Marne."
            ],
            [
                "Définition d'une guerre totale ?",
                "Mobilisation complète de l'armée, de l'économie, des civils et de la propagande."
            ],
            [
                "Surnom des ouvrières des usines d'armement ?",
                "Les munitionnettes (ou 'munettes')."
            ],
            [
                "Bataille emblématique de 1916 en France ?",
                "Verdun."
            ],
            [
                "Pays qui entre en guerre aux côtés de l'Entente en 1917 ?",
                "Les États-Unis."
            ],
            [
                "Événement qui fait sortir la Russie du conflit ?",
                "Les révolutions russes de 1917 (et Brest-Litovsk)."
            ],
            [
                "Date de l'armistice ?",
                "11 novembre 1918."
            ],
            [
                "Traité de paix signé avec l'Allemagne ?",
                "Le traité de Versailles (28 juin 1919)."
            ],
            [
                "Génocide commis pendant 14-18 ?",
                "Le génocide des Arméniens (1915–1916)."
            ],
            [
                "[1re Guerre mondiale · Vérif #11] Quelle est la réponse exacte à : Date de l'attentat de Sarajevo ?",
                "28 juin 1914."
            ],
            [
                "[1re Guerre mondiale · Flash #12] Complète / retiens : La bataille de la Marne.",
                "Question associée : Bataille qui stoppe l'avancée allemande en 1914 ?"
            ],
            [
                "[1re Guerre mondiale · Repère #13] Résume en une phrase : Définition d'une guerre totale ?",
                "Mobilisation complète de l'armée, de l'économie, des civils et de la propagande."
            ],
            [
                "[1re Guerre mondiale · Vérif #14] Quelle est la réponse exacte à : Surnom des ouvrières des usines d'armement ?",
                "Les munitionnettes (ou 'munettes')."
            ],
            [
                "[1re Guerre mondiale · Flash #15] Complète / retiens : Verdun.",
                "Question associée : Bataille emblématique de 1916 en France ?"
            ],
            [
                "[1re Guerre mondiale · Repère #16] Résume en une phrase : Pays qui entre en guerre aux côtés de l'Entente en 1917 ?",
                "Les États-Unis."
            ],
            [
                "[1re Guerre mondiale · Vérif #17] Quelle est la réponse exacte à : Événement qui fait sortir la Russie du conflit ?",
                "Les révolutions russes de 1917 (et Brest-Litovsk)."
            ],
            [
                "[1re Guerre mondiale · Flash #18] Complète / retiens : 11 novembre 1918.",
                "Question associée : Date de l'armistice ?"
            ],
            [
                "[1re Guerre mondiale · Repère #19] Résume en une phrase : Traité de paix signé avec l'Allemagne ?",
                "Le traité de Versailles (28 juin 1919)."
            ],
            [
                "[1re Guerre mondiale · Vérif #20] Quelle est la réponse exacte à : Génocide commis pendant 14-18 ?",
                "Le génocide des Arméniens (1915–1916)."
            ],
            [
                "[1re Guerre mondiale · Flash #21] Complète / retiens : 28 juin 1914.",
                "Question associée : Date de l'attentat de Sarajevo ?"
            ],
            [
                "[1re Guerre mondiale · Repère #22] Résume en une phrase : Bataille qui stoppe l'avancée allemande en 1914 ?",
                "La bataille de la Marne."
            ],
            [
                "[1re Guerre mondiale · Vérif #23] Quelle est la réponse exacte à : Définition d'une guerre totale ?",
                "Mobilisation complète de l'armée, de l'économie, des civils et de la propagande."
            ],
            [
                "[1re Guerre mondiale · Flash #24] Complète / retiens : Les munitionnettes (ou 'munettes').",
                "Question associée : Surnom des ouvrières des usines d'armement ?"
            ],
            [
                "[1re Guerre mondiale · Repère #25] Résume en une phrase : Bataille emblématique de 1916 en France ?",
                "Verdun."
            ],
            [
                "[1re Guerre mondiale · Vérif #26] Quelle est la réponse exacte à : Pays qui entre en guerre aux côtés de l'Entente en 1917 ?",
                "Les États-Unis."
            ],
            [
                "[1re Guerre mondiale · Flash #27] Complète / retiens : Les révolutions russes de 1917 (et Brest-Litovsk).",
                "Question associée : Événement qui fait sortir la Russie du conflit ?"
            ],
            [
                "[1re Guerre mondiale · Repère #28] Résume en une phrase : Date de l'armistice ?",
                "11 novembre 1918."
            ],
            [
                "[1re Guerre mondiale · Vérif #29] Quelle est la réponse exacte à : Traité de paix signé avec l'Allemagne ?",
                "Le traité de Versailles (28 juin 1919)."
            ],
            [
                "[1re Guerre mondiale · Flash #30] Complète / retiens : Le génocide des Arméniens (1915–1916).",
                "Question associée : Génocide commis pendant 14-18 ?"
            ]
        ],
        "qcm": [
            {
                "q": "Quel événement déclenche la crise de juillet 1914 ?",
                "choix": [
                    "L'attentat de Sarajevo",
                    "La bataille de Verdun",
                    "Le krach de 1929",
                    "L'appel du 18 juin"
                ],
                "bon": 0,
                "explication": "L'archiduc François-Ferdinand est assassiné à Sarajevo le 28 juin 1914."
            },
            {
                "q": "Quelle bataille marque l'arrêt de la guerre de mouvement en 1914 ?",
                "choix": [
                    "La Somme",
                    "La Marne",
                    "Stalingrad",
                    "Ypres"
                ],
                "bon": 1,
                "explication": "La Marne (septembre 1914) stabilise le front occidental."
            },
            {
                "q": "Que désigne l'expression 'guerre totale' ?",
                "choix": [
                    "Une guerre sans civils",
                    "La mobilisation militaire, économique, médiatique et civile",
                    "Un conflit naval uniquement",
                    "Une guerre courte"
                ],
                "bon": 1,
                "explication": "L'État mobilise toutes les ressources du pays, y compris l'arrière."
            },
            {
                "q": "En quelle année se déroule la bataille de Verdun ?",
                "choix": [
                    "1914",
                    "1915",
                    "1916",
                    "1918"
                ],
                "bon": 2,
                "explication": "Verdun s'étend de février à décembre 1916."
            },
            {
                "q": "Quel événement majeur modifie l'équilibre des forces en 1917 ?",
                "choix": [
                    "La chute du mur de Berlin",
                    "L'entrée en guerre des États-Unis et la sortie de la Russie",
                    "La signature du traité de Rome",
                    "La bataille de Normandie"
                ],
                "bon": 1,
                "explication": "La Russie quitte le conflit après 1917 tandis que les États-Unis rejoignent l'Entente."
            },
            {
                "q": "Quand est signé l'armistice de la Première Guerre mondiale ?",
                "choix": [
                    "11 novembre 1918",
                    "28 juin 1919",
                    "8 mai 1945",
                    "3 septembre 1939"
                ],
                "bon": 0,
                "explication": "L'armistice est signé le 11 novembre 1918."
            },
            {
                "q": "Quel traité impose de lourdes réparations à l'Allemagne ?",
                "choix": [
                    "Traité de Trianon",
                    "Traité de Versailles",
                    "Accords de Munich",
                    "Traité de Maastricht"
                ],
                "bon": 1,
                "explication": "Signé le 28 juin 1919, il redessine l'Europe et pèse sur l'Allemagne."
            },
            {
                "q": "Quel génocide a lieu durant la Première Guerre mondiale ?",
                "choix": [
                    "La Shoah",
                    "Le génocide des Arméniens",
                    "Le génocide au Cambodge",
                    "Le génocide au Rwanda"
                ],
                "bon": 1,
                "explication": "Entre 1915 et 1916, l'Empire ottoman perpètre le génocide des Arméniens."
            },
            {
                "q": "Quel territoire la France récupère-t-elle en 1919 ?",
                "choix": [
                    "La Belgique",
                    "L'Alsace-Moselle",
                    "La Catalogne",
                    "La Rhénanie"
                ],
                "bon": 1,
                "explication": "L'Alsace et la Moselle reviennent à la France après la victoire alliée."
            },
            {
                "q": "Quelle organisation est créée en 1919 pour tenter de garantir la paix ?",
                "choix": [
                    "L'ONU",
                    "La SDN (Société des Nations)",
                    "L'OTAN",
                    "L'UNESCO"
                ],
                "bon": 1,
                "explication": "La SDN est créée après 1919, avant d'être remplacée par l'ONU en 1945."
            }
        ],
        "quiz": [
            [
                "La guerre de tranchées domine le front ouest dès l'automne 1914.",
                True,
                "Après la Marne, les armées s'enterrent."
            ],
            [
                "Les femmes n'ont joué aucun rôle économique en 1914–1918.",
               False,
                "Elles ont massivement remplacé les hommes dans les usines et les champs."
            ],
            [
                "Le traité de Versailles a été signé en 1919.",
                true,
                "Le 28 juin 1919."
            ],
            [
                "Les États-Unis sont entrés en guerre dès août 1914.",
                false,
                "Ils entrent en guerre en avril 1917."
            ],
            [
                "La propagande et la censure faisaient partie de la guerre totale.",
                true,
                "Elles encadraient le moral des soldats et des civils."
            ],
            [
                "L'Empire austro-hongrois a survécu intact après 1918.",
                false,
                "Il s'est disloqué en plusieurs États."
            ],
            [
                "Le génocide des Arméniens a débuté en 1915.",
                true,
                "Dès le printemps 1915 dans l'Empire ottoman."
            ],
            [
                "L'armistice de 1918 a eu lieu le 8 mai.",
                false,
                "Le 8 mai correspond à la capitulation allemande de 1945."
            ],
            [
                "Les poilus désignaient les soldats français de 14–18.",
                true,
                "Surnom lié à leur apparence dans les tranchées."
            ],
            [
                "La SDN a réussi à empêcher la Seconde Guerre mondiale.",
                false,
                "Elle s'est révélée impuissante face aux agressions des années 1930."
            ]
        ]
    },
    "hist_3e_ww2": {
        "matiere": "Histoire-Géographie",
        "niveau": "3e",
        "icone": "🌍",
        "titre": "La Seconde Guerre mondiale (1939–1945)",
        "resume": "Guerre d'anéantissement, occupation et collaboration, Résistance, génocides (Shoah), Libération et bilan de 1945.",
        "video": "",
        "cours": [
            {
                "titre": "1. Montée des totalitarismes et déclenchement (1939)",
                "texte": "Après la crise de 1929, les régimes totalitaires (nazisme en Allemagne, fascisme en Italie, stalinisme en URSS) bouleversent l'Europe. L'invasion de la Pologne par l'Allemagne (1er septembre 1939) entraîne l'entrée en guerre de la France et du Royaume-Uni.",
                "exemple": "Le pacte germano-soviétique (août 1939) partage temporairement l'Europe centrale avant l'attaque de l'URSS en 1941.",
                "piege": "Confondre l'invasion de la Pologne (1939) avec l'attaque de Pearl Harbor (décembre 1941)."
            },
            {
                "titre": "2. Défaite de 1940, régime de Vichy et Résistance",
                "texte": "En mai–juin 1940, l'armée allemande submerge la France. Le maréchal Pétain demande l'armistice et instaure l'État français à Vichy, qui pratique la collaboration (statut des Juifs, STO). Face à lui, le général de Gaulle lance l'appel du 18 juin 1940 et la Résistance intérieure s'unifie au sein du CNR (Jean Moulin).",
                "exemple": "Le programme du CNR (1944) prépare la démocratie sociale française (Sécurité sociale, droit de vote des femmes).",
                "piege": "Croire que Vichy était un simple bouclier neutre : il a activement collaboré avec l'occupant nazi."
            },
            {
                "titre": "3. Guerre d'anéantissement et génocides",
                "texte": "À partir de 1941, le conflit devient une guerre d'anéantissement (front de l'Est, Pacifique). Les nazis organisent l'extermination systématique des Juifs d'Europe (Shoah, environ 6 millions de victimes) et des Tsiganes dans des centres comme Auschwitz-Birkenau.",
                "exemple": "Les Einsatzgruppen fusillent en masse à l'Est avant le développement des chambres à gaz dans les centres d'extermination.",
                "piege": "Confondre camps de concentration (détention, travail forcé) et centres d'extermination (mise à mort industrielle)."
            },
            {
                "titre": "4. Tournants de 1942–1945 et nouvel ordre mondial",
                "texte": "Stalingrad, El-Alamein et Midway brisent l'élan de l'Axe. Les débarquements de 1944 (Normandie, Provence) libèrent l'Europe occidentale. Après la capitulation allemande (8 mai 1945) et les bombardements nucléaires d'Hiroshima et Nagasaki (août 1945), l'ONU est créée et la guerre froide s'amorce.",
                "exemple": "La Charte des Nations unies (1945) et la Déclaration universelle des droits de l'homme (1948) posent de nouvelles normes internationales.",
                "piege": "Oublier le rôle décisif du front de l'Est (URSS) dans l'usure de la Wehrmacht."
            }
        ],
        "cartes": [
            [
                "Début de la Seconde Guerre mondiale en Europe ?",
                "1er septembre 1939 (invasion de la Pologne)."
            ],
            [
                "Chef du régime de Vichy ?",
                "Philippe Pétain."
            ],
            [
                "Date de l'appel du général de Gaulle ?",
                "18 juin 1940."
            ],
            [
                "Qui unifie la Résistance intérieure française ?",
                "Jean Moulin (CNR)."
            ],
            [
                "Qu'est-ce que le STO ?",
                "Service du travail obligatoire vers l'Allemagne."
            ],
            [
                "Bataille décisive sur le front de l'Est (1942–1943) ?",
                "Stalingrad."
            ],
            [
                "Date du débarquement de Normandie ?",
                "6 juin 1944."
            ],
            [
                "Extermination systématique des Juifs d'Europe ?",
                "La Shoah."
            ],
            [
                "Capitulation de l'Allemagne nazie ?",
                "8 mai 1945."
            ],
            [
                "Organisation créée en 1945 pour la paix ?",
                "L'ONU."
            ],
            [
                "[2de Guerre mondiale · Vérif #11] Quelle est la réponse exacte à : Début de la Seconde Guerre mondiale en Europe ?",
                "1er septembre 1939 (invasion de la Pologne)."
            ],
            [
                "[2de Guerre mondiale · Flash #12] Complète / retiens : Philippe Pétain.",
                "Question associée : Chef du régime de Vichy ?"
            ],
            [
                "[2de Guerre mondiale · Repère #13] Résume en une phrase : Date de l'appel du général de Gaulle ?",
                "18 juin 1940."
            ],
            [
                "[2de Guerre mondiale · Vérif #14] Quelle est la réponse exacte à : Qui unifie la Résistance intérieure française ?",
                "Jean Moulin (CNR)."
            ],
            [
                "[2de Guerre mondiale · Flash #15] Complète / retiens : Service du travail obligatoire vers l'Allemagne.",
                "Question associée : Qu'est-ce que le STO ?"
            ],
            [
                "[2de Guerre mondiale · Repère #16] Résume en une phrase : Bataille décisive sur le front de l'Est (1942–1943) ?",
                "Stalingrad."
            ],
            [
                "[2de Guerre mondiale · Vérif #17] Quelle est la réponse exacte à : Date du débarquement de Normandie ?",
                "6 juin 1944."
            ],
            [
                "[2de Guerre mondiale · Flash #18] Complète / retiens : La Shoah.",
                "Question associée : Extermination systématique des Juifs d'Europe ?"
            ],
            [
                "[2de Guerre mondiale · Repère #19] Résume en une phrase : Capitulation de l'Allemagne nazie ?",
                "8 mai 1945."
            ],
            [
                "[2de Guerre mondiale · Vérif #20] Quelle est la réponse exacte à : Organisation créée en 1945 pour la paix ?",
                "L'ONU."
            ],
            [
                "[2de Guerre mondiale · Flash #21] Complète / retiens : 1er septembre 1939 (invasion de la Pologne).",
                "Question associée : Début de la Seconde Guerre mondiale en Europe ?"
            ],
            [
                "[2de Guerre mondiale · Repère #22] Résume en une phrase : Chef du régime de Vichy ?",
                "Philippe Pétain."
            ],
            [
                "[2de Guerre mondiale · Vérif #23] Quelle est la réponse exacte à : Date de l'appel du général de Gaulle ?",
                "18 juin 1940."
            ],
            [
                "[2de Guerre mondiale · Flash #24] Complète / retiens : Jean Moulin (CNR).",
                "Question associée : Qui unifie la Résistance intérieure française ?"
            ],
            [
                "[2de Guerre mondiale · Repère #25] Résume en une phrase : Qu'est-ce que le STO ?",
                "Service du travail obligatoire vers l'Allemagne."
            ],
            [
                "[2de Guerre mondiale · Vérif #26] Quelle est la réponse exacte à : Bataille décisive sur le front de l'Est (1942–1943) ?",
                "Stalingrad."
            ],
            [
                "[2de Guerre mondiale · Flash #27] Complète / retiens : 6 juin 1944.",
                "Question associée : Date du débarquement de Normandie ?"
            ],
            [
                "[2de Guerre mondiale · Repère #28] Résume en une phrase : Extermination systématique des Juifs d'Europe ?",
                "La Shoah."
            ],
            [
                "[2de Guerre mondiale · Vérif #29] Quelle est la réponse exacte à : Capitulation de l'Allemagne nazie ?",
                "8 mai 1945."
            ],
            [
                "[2de Guerre mondiale · Flash #30] Complète / retiens : L'ONU.",
                "Question associée : Organisation créée en 1945 pour la paix ?"
            ]
        ],
        "qcm": [
            {
                "q": "Quel événement déclenche officiellement la Seconde Guerre mondiale en Europe ?",
                "choix": [
                    "L'invasion de la Pologne (1939)",
                    "La bataille de Stalingrad",
                    "L'appel du 18 juin",
                    "La conférence de Yalta"
                ],
                "bon": 0,
                "explication": "L'Allemagne envahit la Pologne le 1er septembre 1939."
            },
            {
                "q": "Quel régime s'installe en France après l'armistice de juin 1940 ?",
                "choix": [
                    "La IVe République",
                    "Le régime de Vichy",
                    "Le Directoire",
                    "La Commune"
                ],
                "bon": 1,
                "explication": "Le maréchal Pétain dirige l'État français à Vichy."
            },
            {
                "q": "Quel organisme unifie les mouvements de Résistance intérieure ?",
                "choix": [
                    "Le CNR",
                    "La Gestapo",
                    "La SDN",
                    "L'OTAN"
                ],
                "bon": 0,
                "explication": "Le Conseil national de la Résistance est unifié sous l'impulsion de Jean Moulin."
            },
            {
                "q": "Que désigne le sigle STO ?",
                "choix": [
                    "Service du travail obligatoire",
                    "Syndicat des transports officiels",
                    "Section tactique de l'Ouest",
                    "Service territorial d'occupation"
                ],
                "bon": 0,
                "explication": "Le STO contraint des travailleurs à partir en Allemagne."
            },
            {
                "q": "Quelle bataille marque un tournant majeur sur le front de l'Est ?",
                "choix": [
                    "Verdun",
                    "Stalingrad",
                    " Waterloo",
                    "Valmy"
                ],
                "bon": 1,
                "explication": "La défaite allemande à Stalingrad (1942–1943) inverse la dynamique à l'Est."
            },
            {
                "q": "En quelle année a lieu le débarquement de Normandie ?",
                "choix": [
                    "1941",
                    "1942",
                    "1944",
                    "1945"
                ],
                "bon": 2,
                "explication": "Le débarquement allié en Normandie a lieu le 6 juin 1944."
            },
            {
                "q": "Qu'est-ce que la Shoah ?",
                "choix": [
                    "Un traité de paix",
                    "L'extermination systématique des Juifs d'Europe par les nazis",
                    "Une alliance militaire",
                    "Un plan économique"
                ],
                "bon": 1,
                "explication": "Environ six millions de Juifs sont assassinés par le régime nazi."
            },
            {
                "q": "Quand est célébrée la victoire en Europe (fin de la guerre contre l'Allemagne) ?",
                "choix": [
                    "11 novembre 1918",
                    "8 mai 1945",
                    "14 juillet 1944",
                    "1er janvier 1946"
                ],
                "bon": 1,
                "explication": "L'Allemagne capitule début mai 1945 (8 mai en Europe)."
            },
            {
                "q": "Quelles villes japonaises subissent un bombardement atomique en août 1945 ?",
                "choix": [
                    "Tokyo et Kyoto",
                    "Hiroshima et Nagasaki",
                    "Osaka et Kobe",
                    "Yokohama et Sapporo"
                ],
                "bon": 1,
                "explication": "Hiroshima (6 août) et Nagasaki (9 août 1945)."
            },
            {
                "q": "Quel conflit idéologique succède rapidement à 1945 ?",
                "choix": [
                    "La guerre de Cent Ans",
                    "La guerre froide",
                    "La guerre de Crimée",
                    "La guerre d'Espagne"
                ],
                "bon": 1,
                "explication": "La guerre froide oppose le bloc américain et le bloc soviétique."
            }
        ],
        "quiz": [
            [
                "Le régime de Vichy a mené une politique de collaboration avec l'Allemagne.",
                true,
                "Collaboration d'État, lois antisémites et STO."
            ],
            [
                "L'appel du 18 juin 1940 a été prononcé depuis Paris.",
                false,
                "Depuis Londres, sur les ondes de la BBC."
            ],
            [
                "La Shoah a fait environ six millions de victimes juives.",
                true,
                "C'est l'ordre de grandeur historique reconnu."
            ],
            [
                "Les femmes françaises ont obtenu le droit de vote en 1944.",
                true,
                "Ordonnance du 21 avril 1944."
            ],
            [
                "Le débarquement de Normandie a eu lieu en 1942.",
                false,
                "Le 6 juin 1944."
            ],
            [
                "Auschwitz-Birkenau était un centre d'extermination nazi.",
                true,
                "Ainsi qu'un complexe concentrationnaire."
            ],
            [
                "L'ONU a été fondée en 1945.",
                true,
                "Charte signée à San Francisco en juin 1945."
            ],
            [
                "La Seconde Guerre mondiale s'est limitée à l'Europe.",
                false,
                "Elle s'est étendue au Pacifique, à l'Asie et à l'Afrique."
            ],
            [
                "Jean Moulin a été arrêté et exécuté par les nazis.",
                true,
                "En 1943 après trahison."
            ],
            [
                "L'URSS n'a joué aucun rôle dans la défaite de l'Allemagne.",
                false,
                "L'Armée rouge a subi des pertes immenses et joué un rôle décisif."
            ]
        ]
    },
    "fr_3e_analyse_syntaxe": {
        "matiere": "Français",
        "niveau": "3e",
        "icone": "📚",
        "titre": "Grammaire, figures de style et analyse de texte",
        "resume": "Propositions relatives, valeurs des temps, accords du participe passé, procédés littéraires et rédaction argumentée.",
        "video": "",
        "cours": [
            {
                "titre": "1. Propositions subordonnées relatives et pronoms",
                "texte": "La subordonnée relative complète un nom ou pronom (antécédent). Le choix du pronom dépend de sa fonction : qui (sujet), que (COD), dont (complément en 'de'), où (lieu/temps), lequel/auquel/duquel.",
                "exemple": "« Le témoignage dont nous disposons » : on dit « disposer de », donc « dont » est indispensable.",
                "piege": "Employer « que » à la place de « dont » quand le verbe de la relative se construit avec « de »."
            },
            {
                "titre": "2. Accords du participe passé",
                "texte": "Employé sans auxiliaire : s'accorde comme un adjectif. Avec « être » : accord avec le sujet. Avec « avoir » : jamais d'accord avec le sujet, uniquement avec le COD s'il est placé avant le verbe.",
                "exemple": "« Les lettres qu'elle a écrites » : COD « que » (lettres, f. pl.) placé avant « a » -> accord.",
                "piege": "Accorder avec le sujet après « avoir » (ex. : *« elle a mangée » est faux)."
            },
            {
                "titre": "3. Figures de style et effet produit",
                "texte": "Distingue comparaison (outil explicite : comme, tel), métaphore (rapprochement direct), hyperbole (exagération), anaphore (répétition en tête) et antithèse (opposition).",
                "exemple": "« Un silence de plomb » : métaphore qui traduit l'oppression et la lourdeur.",
                "piege": "Nommer la figure sans expliquer ce qu'elle révèle du texte."
            },
            {
                "titre": "4. Valeurs des temps du récit",
                "texte": "L'imparfait plante le décor, exprime la durée ou l'habitude ; le passé simple fait avancer l'action principale (événements bornés, soudains).",
                "exemple": "« La pluie tombait sans cesse ; soudain, la porte s'ouvrit. »",
                "piege": "Confondre valeur temporelle (passé) et valeur aspectuelle (accompli/inaccompli)."
            }
        ],
        "cartes": [
            [
                "Fonction de « qui » dans une relative ?",
                "Sujet du verbe de la subordonnée relative."
            ],
            [
                "Pronom remplaçant « de ce livre » ?",
                "Dont."
            ],
            [
                "Accord du participe passé avec « être » ?",
                "Avec le sujet (genre et nombre)."
            ],
            [
                "Accord avec « avoir » ?",
                "Avec le COD s'il est placé avant le verbe."
            ],
            [
                "Outil typique de la comparaison ?",
                "Comme, tel, semblable à, pareil à."
            ],
            [
                "Définition de l'hyperbole ?",
                "Exagération pour amplifier une idée ou une émotion."
            ],
            [
                "Définition de l'anaphore ?",
                "Répétition d'un mot ou groupe en début de phrase ou de vers."
            ],
            [
                "Valeur principale de l'imparfait ?",
                "Description, arrière-plan, durée, habitude."
            ],
            [
                "Valeur principale du passé simple ?",
                "Action de premier plan, soudaine ou bornée."
            ],
            [
                "Différence auteur / narrateur ?",
                "L'auteur est réel ; le narrateur est une voix fictive."
            ],
            [
                "[Français 3e · Vérif #11] Quelle est la réponse exacte à : Fonction de « qui » dans une relative ?",
                "Sujet du verbe de la subordonnée relative."
            ],
            [
                "[Français 3e · Flash #12] Complète / retiens : Dont.",
                "Question associée : Pronom remplaçant « de ce livre » ?"
            ],
            [
                "[Français 3e · Repère #13] Résume en une phrase : Accord du participe passé avec « être » ?",
                "Avec le sujet (genre et nombre)."
            ],
            [
                "[Français 3e · Vérif #14] Quelle est la réponse exacte à : Accord avec « avoir » ?",
                "Avec le COD s'il est placé avant le verbe."
            ],
            [
                "[Français 3e · Flash #15] Complète / retiens : Comme, tel, semblable à, pareil à.",
                "Question associée : Outil typique de la comparaison ?"
            ],
            [
                "[Français 3e · Repère #16] Résume en une phrase : Définition de l'hyperbole ?",
                "Exagération pour amplifier une idée ou une émotion."
            ],
            [
                "[Français 3e · Vérif #17] Quelle est la réponse exacte à : Définition de l'anaphore ?",
                "Répétition d'un mot ou groupe en début de phrase ou de vers."
            ],
            [
                "[Français 3e · Flash #18] Complète / retiens : Description, arrière-plan, durée, habitude.",
                "Question associée : Valeur principale de l'imparfait ?"
            ],
            [
                "[Français 3e · Repère #19] Résume en une phrase : Valeur principale du passé simple ?",
                "Action de premier plan, soudaine ou bornée."
            ],
            [
                "[Français 3e · Vérif #20] Quelle est la réponse exacte à : Différence auteur / narrateur ?",
                "L'auteur est réel ; le narrateur est une voix fictive."
            ],
            [
                "[Français 3e · Flash #21] Complète / retiens : Sujet du verbe de la subordonnée relative.",
                "Question associée : Fonction de « qui » dans une relative ?"
            ],
            [
                "[Français 3e · Repère #22] Résume en une phrase : Pronom remplaçant « de ce livre » ?",
                "Dont."
            ],
            [
                "[Français 3e · Vérif #23] Quelle est la réponse exacte à : Accord du participe passé avec « être » ?",
                "Avec le sujet (genre et nombre)."
            ],
            [
                "[Français 3e · Flash #24] Complète / retiens : Avec le COD s'il est placé avant le verbe.",
                "Question associée : Accord avec « avoir » ?"
            ],
            [
                "[Français 3e · Repère #25] Résume en une phrase : Outil typique de la comparaison ?",
                "Comme, tel, semblable à, pareil à."
            ],
            [
                "[Français 3e · Vérif #26] Quelle est la réponse exacte à : Définition de l'hyperbole ?",
                "Exagération pour amplifier une idée ou une émotion."
            ],
            [
                "[Français 3e · Flash #27] Complète / retiens : Répétition d'un mot ou groupe en début de phrase ou de vers.",
                "Question associée : Définition de l'anaphore ?"
            ],
            [
                "[Français 3e · Repère #28] Résume en une phrase : Valeur principale de l'imparfait ?",
                "Description, arrière-plan, durée, habitude."
            ],
            [
                "[Français 3e · Vérif #29] Quelle est la réponse exacte à : Valeur principale du passé simple ?",
                "Action de premier plan, soudaine ou bornée."
            ],
            [
                "[Français 3e · Flash #30] Complète / retiens : L'auteur est réel ; le narrateur est une voix fictive.",
                "Question associée : Différence auteur / narrateur ?"
            ]
        ],
        "qcm": [
            {
                "q": "Dans « La ville où j'ai grandi », « où » est…",
                "choix": [
                    "un pronom relatif CC de lieu",
                    "une conjonction de coordination",
                    "un déterminant démonstratif",
                    "un adverbe interrogatif"
                ],
                "bon": 0,
                "explication": "Il complète l'antécédent « la ville » et indique le lieu."
            },
            {
                "q": "Complète : « L'ouvrage … tu parles ».",
                "choix": [
                    "qui",
                    "que",
                    "dont",
                    "où"
                ],
                "bon": 2,
                "explication": "On dit « parler de » : « dont » reprend « de cet ouvrage »."
            },
            {
                "q": "Dans « Les pommes qu'il a cueillies », pourquoi -ies ?",
                "choix": [
                    "Accord avec le sujet",
                    "Accord avec le COD antéposé « que »",
                    "Accord obligatoire avec « avoir »",
                    "Faute d'orthographe"
                ],
                "bon": 1,
                "explication": "Le COD « que » (les pommes) est placé avant « a »."
            },
            {
                "q": "Quelle figure repose sur une opposition marquée ?",
                "choix": [
                    "L'antithèse",
                    "La périphrase",
                    "La litote",
                    "L'allitération"
                ],
                "bon": 0,
                "explication": "L'antithèse rapproche deux idées contraires."
            },
            {
                "q": "« Je meurs de faim » est un exemple de…",
                "choix": [
                    "euphémisme",
                    "hyperbole",
                    "litote",
                    "antiphrase"
                ],
                "bon": 1,
                "explication": "C'est une exagération expressive."
            },
            {
                "q": "Quel temps fait avancer l'action au premier plan dans un récit passé ?",
                "choix": [
                    "L'imparfait",
                    "Le passé simple",
                    "Le conditionnel présent",
                    "Le présent de vérité générale"
                ],
                "bon": 1,
                "explication": "Le passé simple marque les événements successifs ou soudains."
            },
            {
                "q": "Dans « Ils se sont souri », le participe passé est invariable car…",
                "choix": [
                    "« sourire à » n'admet pas de COD direct",
                    "le sujet est féminin",
                    "c'est du passé simple",
                    "il y a un adverbe"
                ],
                "bon": 0,
                "explication": "« Sourire » est intransitif (sourire à quelqu'un)."
            },
            {
                "q": "Qu'est-ce qu'une périphrase ?",
                "choix": [
                    "Une figure de répétition",
                    "Remplacer un mot par une expression qui le définit",
                    "Une négation double",
                    "Un jeu de rimes"
                ],
                "bon": 1,
                "explication": "Ex. : « la Ville Lumière » pour Paris."
            },
            {
                "q": "Quel registre vise à faire rire en critiquant ?",
                "choix": [
                    "Lyrique",
                    "Satirique",
                    "Épique",
                    "Pathétique"
                ],
                "bon": 1,
                "explication": "Le registre satirique associe moquerie et critique."
            },
            {
                "q": "Lors de la dictée, quelle étape est prioritaire à la relecture ?",
                "choix": [
                    "Changer le style",
                    "Vérifier les chaînes d'accords (sujet/verbe, GN, participes)",
                    "Ajouter des adjectifs",
                    "Supprimer la ponctuation"
                ],
                "bon": 1,
                "explication": "Une relecture méthodique par chaîne d'accord évite l'essentiel des fautes."
            }
        ],
        "quiz": [
            [
                "Le participe passé employé avec « être » s'accorde avec le sujet.",
                true,
                "Règle générale de l'auxiliaire être."
            ],
            [
                "Une métaphore utilise obligatoirement le mot « comme ».",
                false,
                "C'est la comparaison qui utilise un outil explicite."
            ],
            [
                "« Dont » peut remplacer un complément introduit par « de ».",
                true,
                "Ex. : le film dont je parle."
            ],
            [
                "Le narrateur est toujours le personnage principal.",
                false,
                "Il peut être un observateur extérieur."
            ],
            [
                "L'anaphore est une répétition en début de segment.",
                true,
                "Très fréquente en poésie et en éloquence."
            ],
            [
                "Avec « avoir », on accorde toujours avec le sujet.",
                false,
                "Jamais avec le sujet (sauf verbes pronominaux à sens réfléchi/réciproque selon règles)."
            ],
            [
                "L'imparfait convient bien pour planter le décor.",
                true,
                "C'est un temps d'arrière-plan."
            ],
            [
                "Une litote atténue pour faire entendre davantage.",
                true,
                "Ex. : « ce n'est pas mal »."
            ],
            [
                "Le passé simple est un temps composé.",
                false,
                "C'est un temps simple."
            ],
            [
                "La ponctuation modifie le sens d'une phrase.",
                true,
                "Virgules, points et deux-points structurent la lecture."
            ]
        ]
    },
    "maths_4e_pythagore": {
        "matiere": "Maths",
        "niveau": "4e",
        "icone": "📐",
        "titre": "Théorème de Pythagore, réciproque et rédaction",
        "resume": "Calculer une longueur dans un triangle rectangle, utiliser la réciproque ou la contraposée, maîtriser les racines carrées.",
        "video": "",
        "cours": [
            {
                "titre": "1. Énoncé direct : calculer une longueur",
                "texte": "Si un triangle est rectangle, le carré de l'hypoténuse est égal à la somme des carrés des deux autres côtés. Rédige : triangle rectangle, égalité, calcul, racine carrée positive.",
                "exemple": "ABC rectangle en A, AB = 6, AC = 8 -> BC² = 36 + 64 = 100 -> BC = 10.",
                "piege": "Additionner les carrés quand on cherche un côté de l'angle droit (il faut soustraire)."
            },
            {
                "titre": "2. Réciproque et contraposée",
                "texte": "Pour tester si un triangle est rectangle, compare séparément le carré du plus grand côté et la somme des carrés des deux autres. Égalité : rectangle (réciproque). Pas d'égalité : non rectangle (contraposée).",
                "exemple": "Côtés 5, 12, 13 : 13² = 169 et 5² + 12² = 169 -> rectangle.",
                "piege": "Écrire l'égalité de Pythagore avant d'avoir prouvé que le triangle est rectangle."
            }
        ],
        "cartes": [
            [
                "Définition de l'hypoténuse ?",
                "Le côté le plus long, opposé à l'angle droit."
            ],
            [
                "Formule pour ABC rectangle en A ?",
                "BC² = AB² + AC²."
            ],
            [
                "Calcul d'un côté de l'angle droit ?",
                "hypoténuse² - autre_côté²."
            ],
            [
                "Racine carrée de 144 ?",
                "12."
            ],
            [
                "Racine carrée de 225 ?",
                "15."
            ],
            [
                "Condition d'application directe ?",
                "Le triangle doit déjà être connu comme rectangle."
            ],
            [
                "Outil pour prouver qu'un triangle n'est pas rectangle ?",
                "La contraposée du théorème de Pythagore."
            ],
            [
                "Outil pour prouver qu'un triangle est rectangle ?",
                "La réciproque du théorème de Pythagore."
            ],
            [
                "Triplet pythagoricien classique ?",
                "(3, 4, 5) ou (6, 8, 10)."
            ],
            [
                "Unité d'une longueur issue d'une racine ?",
                "La même unité que les côtés donnés."
            ],
            [
                "[Pythagore 4e · Vérif #11] Quelle est la réponse exacte à : Définition de l'hypoténuse ?",
                "Le côté le plus long, opposé à l'angle droit."
            ],
            [
                "[Pythagore 4e · Flash #12] Complète / retiens : BC² = AB² + AC².",
                "Question associée : Formule pour ABC rectangle en A ?"
            ],
            [
                "[Pythagore 4e · Repère #13] Résume en une phrase : Calcul d'un côté de l'angle droit ?",
                "hypoténuse² - autre_côté²."
            ],
            [
                "[Pythagore 4e · Vérif #14] Quelle est la réponse exacte à : Racine carrée de 144 ?",
                "12."
            ],
            [
                "[Pythagore 4e · Flash #15] Complète / retiens : 15.",
                "Question associée : Racine carrée de 225 ?"
            ],
            [
                "[Pythagore 4e · Repère #16] Résume en une phrase : Condition d'application directe ?",
                "Le triangle doit déjà être connu comme rectangle."
            ],
            [
                "[Pythagore 4e · Vérif #17] Quelle est la réponse exacte à : Outil pour prouver qu'un triangle n'est pas rectangle ?",
                "La contraposée du théorème de Pythagore."
            ],
            [
                "[Pythagore 4e · Flash #18] Complète / retiens : La réciproque du théorème de Pythagore.",
                "Question associée : Outil pour prouver qu'un triangle est rectangle ?"
            ],
            [
                "[Pythagore 4e · Repère #19] Résume en une phrase : Triplet pythagoricien classique ?",
                "(3, 4, 5) ou (6, 8, 10)."
            ],
            [
                "[Pythagore 4e · Vérif #20] Quelle est la réponse exacte à : Unité d'une longueur issue d'une racine ?",
                "La même unité que les côtés donnés."
            ],
            [
                "[Pythagore 4e · Flash #21] Complète / retiens : Le côté le plus long, opposé à l'angle droit.",
                "Question associée : Définition de l'hypoténuse ?"
            ],
            [
                "[Pythagore 4e · Repère #22] Résume en une phrase : Formule pour ABC rectangle en A ?",
                "BC² = AB² + AC²."
            ],
            [
                "[Pythagore 4e · Vérif #23] Quelle est la réponse exacte à : Calcul d'un côté de l'angle droit ?",
                "hypoténuse² - autre_côté²."
            ],
            [
                "[Pythagore 4e · Flash #24] Complète / retiens : 12.",
                "Question associée : Racine carrée de 144 ?"
            ],
            [
                "[Pythagore 4e · Repère #25] Résume en une phrase : Racine carrée de 225 ?",
                "15."
            ],
            [
                "[Pythagore 4e · Vérif #26] Quelle est la réponse exacte à : Condition d'application directe ?",
                "Le triangle doit déjà être connu comme rectangle."
            ],
            [
                "[Pythagore 4e · Flash #27] Complète / retiens : La contraposée du théorème de Pythagore.",
                "Question associée : Outil pour prouver qu'un triangle n'est pas rectangle ?"
            ],
            [
                "[Pythagore 4e · Repère #28] Résume en une phrase : Outil pour prouver qu'un triangle est rectangle ?",
                "La réciproque du théorème de Pythagore."
            ],
            [
                "[Pythagore 4e · Vérif #29] Quelle est la réponse exacte à : Triplet pythagoricien classique ?",
                "(3, 4, 5) ou (6, 8, 10)."
            ],
            [
                "[Pythagore 4e · Flash #30] Complète / retiens : La même unité que les côtés donnés.",
                "Question associée : Unité d'une longueur issue d'une racine ?"
            ]
        ],
        "qcm": [
            {
                "q": "Dans RST rectangle en S, RS = 6 et ST = 8. Que vaut RT ?",
                "choix": [
                    "10",
                    "14",
                    "48",
                    "2"
                ],
                "bon": 0,
                "explication": "RT² = 6² + 8² = 100, donc RT = 10."
            },
            {
                "q": "Dans DEF rectangle en E, DF = 13 et EF = 5. Que vaut DE ?",
                "choix": [
                    "8",
                    "12",
                    "18",
                    "144"
                ],
                "bon": 1,
                "explication": "DE² = 13² - 5² = 144, donc DE = 12."
            },
            {
                "q": "Quel est le côté le plus long d'un triangle rectangle ?",
                "choix": [
                    "La hauteur",
                    "L'hypoténuse",
                    "La médiane",
                    "Le côté adjacent"
                ],
                "bon": 1,
                "explication": "L'hypoténuse est opposée à l'angle droit."
            },
            {
                "q": "Un triangle de côtés 3, 4 et 5 est-il rectangle ?",
                "choix": [
                    "Oui",
                    "Non",
                    "Impossible à savoir",
                    "Seulement s'il est isocèle"
                ],
                "bon": 0,
                "explication": "5² = 25 et 3² + 4² = 9 + 16 = 25."
            },
            {
                "q": "Que vaut √81 ?",
                "choix": [
                    "9",
                    "81",
                    "18",
                    "3"
                ],
                "bon": 0,
                "explication": "9² = 81."
            },
            {
                "q": "Si AB² + AC² ≠ BC², que peut-on conclure ?",
                "choix": [
                    "ABC est rectangle en A",
                    "ABC n'est pas rectangle",
                    "BC = 0",
                    "Rien"
                ],
                "bon": 1,
                "explication": "Par contraposée, le triangle n'est pas rectangle."
            },
            {
                "q": "Quel est le carré de 11 ?",
                "choix": [
                    "22",
                    "121",
                    "111",
                    "101"
                ],
                "bon": 1,
                "explication": "11 × 11 = 121."
            },
            {
                "q": "Dans MNP rectangle en P, quel côté est l'hypoténuse ?",
                "choix": [
                    "MP",
                    "NP",
                    "MN",
                    "PN"
                ],
                "bon": 2,
                "explication": "Le sommet de l'angle droit est P, donc l'hypoténuse est MN."
            },
            {
                "q": "Si x² = 49 avec x > 0, alors x =",
                "choix": [
                    "7",
                    "-7",
                    "24,5",
                    "14"
                ],
                "bon": 0,
                "explication": "Une longueur est positive."
            },
            {
                "q": "Peut-on appliquer Pythagore dans un triangle équilatéral ?",
                "choix": [
                    "Non directement",
                    "Oui toujours",
                    "Seulement en 3e",
                    "Oui avec cosinus"
                ],
                "bon": 0,
                "explication": "Il faut un angle droit (on peut couper en deux triangles rectangles)."
            }
        ],
        "quiz": [
            [
                "Le théorème de Pythagore s'applique à tout triangle.",
                false,
                "Uniquement aux triangles rectangles."
            ],
            [
                "6² + 8² = 10².",
                true,
                "36 + 64 = 100."
            ],
            [
                "La racine carrée d'un nombre négatif existe dans ℝ.",
                false,
                "Pas dans l'ensemble des réels."
            ],
            [
                "L'hypoténuse est opposée à l'angle droit.",
                true,
                "Définition géométrique."
            ],
            [
                "Pour trouver un côté de l'angle droit, on additionne les carrés.",
                false,
                "On soustrait le carré de l'autre côté à celui de l'hypoténuse."
            ],
            [
                "Un triangle de côtés 2, 3 et 4 est rectangle.",
                false,
                "4² = 16 ≠ 4 + 9 = 13."
            ],
            [
                "√100 = 10.",
                true,
                "10² = 100."
            ],
            [
                "La réciproque sert à calculer une longueur.",
                false,
                "Elle sert à démontrer qu'un triangle est rectangle."
            ],
            [
                "Dans un triangle rectangle, les deux angles aigus sont complémentaires.",
                true,
                "Leur somme vaut 90°."
            ],
            [
                "15² = 225.",
                true,
                "15 × 15 = 225."
            ]
        ]
    },
    "svt_5e_photosynthese": {
        "matiere": "SVT",
        "niveau": "5e",
        "icone": "🌿",
        "titre": "Photosynthèse, nutrition et respiration des végétaux",
        "resume": "Échanges gazeux, chlorophylle, matière organique, besoins minéraux et respiration cellulaire.",
        "video": "",
        "cours": [
            {
                "titre": "1. Production de matière organique",
                "texte": "Les plantes chlorophylliennes fabriquent leur propre matière organique (glucides) à partir d'eau, de sels minéraux, de CO₂ et d'énergie lumineuse.",
                "exemple": "À la lumière, une feuille absorbe du CO₂ et rejette du dioxygène (O₂).",
                "piege": "Dire que la plante 'mange' de la terre : elle prélève de l'eau et des ions minéraux."
            },
            {
                "titre": "2. Chloroplastes et respiration",
                "texte": "La photosynthèse a lieu dans les chloroplastes (chlorophylle). En parallèle, les cellules végétales respirent jour et nuit (absorption d'O₂, rejet de CO₂).",
                "exemple": "À l'obscurité, seule la respiration se manifeste nettement dans les échanges gazeux.",
                "piege": "Croire que les plantes ne respirent pas."
            }
        ],
        "cartes": [
            [
                "Organite contenant la chlorophylle ?",
                "Le chloroplaste."
            ],
            [
                "Gaz consommé par la photosynthèse ?",
                "Le dioxyde de carbone (CO₂)."
            ],
            [
                "Gaz rejeté par la photosynthèse ?",
                "Le dioxygène (O₂)."
            ],
            [
                "Source d'énergie de la photosynthèse ?",
                "La lumière."
            ],
            [
                "Qualificatif d'un organisme autotrophe ?",
                "Il fabrique sa matière organique à partir d'éléments minéraux."
            ],
            [
                "Éléments prélevés dans le sol ?",
                "L'eau et les sels minéraux."
            ],
            [
                "Les plantes respirent-elles la nuit ?",
                "Oui, en continu (jour et nuit)."
            ],
            [
                "Où se font les échanges gazeux principaux ?",
                "Au niveau des feuilles (stomates)."
            ],
            [
                "Les champignons sont-ils chlorophylliens ?",
                "Non."
            ],
            [
                "Produit organique fabriqué ?",
                "Des glucides (sucres, amidon)."
            ],
            [
                "[SVT Photosynthèse · Vérif #11] Quelle est la réponse exacte à : Organite contenant la chlorophylle ?",
                "Le chloroplaste."
            ],
            [
                "[SVT Photosynthèse · Flash #12] Complète / retiens : Le dioxyde de carbone (CO₂).",
                "Question associée : Gaz consommé par la photosynthèse ?"
            ],
            [
                "[SVT Photosynthèse · Repère #13] Résume en une phrase : Gaz rejeté par la photosynthèse ?",
                "Le dioxygène (O₂)."
            ],
            [
                "[SVT Photosynthèse · Vérif #14] Quelle est la réponse exacte à : Source d'énergie de la photosynthèse ?",
                "La lumière."
            ],
            [
                "[SVT Photosynthèse · Flash #15] Complète / retiens : Il fabrique sa matière organique à partir d'éléments minéraux.",
                "Question associée : Qualificatif d'un organisme autotrophe ?"
            ],
            [
                "[SVT Photosynthèse · Repère #16] Résume en une phrase : Éléments prélevés dans le sol ?",
                "L'eau et les sels minéraux."
            ],
            [
                "[SVT Photosynthèse · Vérif #17] Quelle est la réponse exacte à : Les plantes respirent-elles la nuit ?",
                "Oui, en continu (jour et nuit)."
            ],
            [
                "[SVT Photosynthèse · Flash #18] Complète / retiens : Au niveau des feuilles (stomates).",
                "Question associée : Où se font les échanges gazeux principaux ?"
            ],
            [
                "[SVT Photosynthèse · Repère #19] Résume en une phrase : Les champignons sont-ils chlorophylliens ?",
                "Non."
            ],
            [
                "[SVT Photosynthèse · Vérif #20] Quelle est la réponse exacte à : Produit organique fabriqué ?",
                "Des glucides (sucres, amidon)."
            ],
            [
                "[SVT Photosynthèse · Flash #21] Complète / retiens : Le chloroplaste.",
                "Question associée : Organite contenant la chlorophylle ?"
            ],
            [
                "[SVT Photosynthèse · Repère #22] Résume en une phrase : Gaz consommé par la photosynthèse ?",
                "Le dioxyde de carbone (CO₂)."
            ],
            [
                "[SVT Photosynthèse · Vérif #23] Quelle est la réponse exacte à : Gaz rejeté par la photosynthèse ?",
                "Le dioxygène (O₂)."
            ],
            [
                "[SVT Photosynthèse · Flash #24] Complète / retiens : La lumière.",
                "Question associée : Source d'énergie de la photosynthèse ?"
            ],
            [
                "[SVT Photosynthèse · Repère #25] Résume en une phrase : Qualificatif d'un organisme autotrophe ?",
                "Il fabrique sa matière organique à partir d'éléments minéraux."
            ],
            [
                "[SVT Photosynthèse · Vérif #26] Quelle est la réponse exacte à : Éléments prélevés dans le sol ?",
                "L'eau et les sels minéraux."
            ],
            [
                "[SVT Photosynthèse · Flash #27] Complète / retiens : Oui, en continu (jour et nuit).",
                "Question associée : Les plantes respirent-elles la nuit ?"
            ],
            [
                "[SVT Photosynthèse · Repère #28] Résume en une phrase : Où se font les échanges gazeux principaux ?",
                "Au niveau des feuilles (stomates)."
            ],
            [
                "[SVT Photosynthèse · Vérif #29] Quelle est la réponse exacte à : Les champignons sont-ils chlorophylliens ?",
                "Non."
            ],
            [
                "[SVT Photosynthèse · Flash #30] Complète / retiens : Des glucides (sucres, amidon).",
                "Question associée : Produit organique fabriqué ?"
            ]
        ],
        "qcm": [
            {
                "q": "Quel gaz est absorbé lors de la photosynthèse ?",
                "choix": [
                    "Dioxygène",
                    "Dioxyde de carbone",
                    "Azote",
                    "Hélium"
                ],
                "bon": 1,
                "explication": "La plante absorbe le CO₂."
            },
            {
                "q": "Quel gaz est libéré lors de la photosynthèse ?",
                "choix": [
                    "Dioxygène",
                    "Monoxyde de carbone",
                    "Méthane",
                    "Argon"
                ],
                "bon": 0,
                "explication": "Elle rejette du O₂."
            },
            {
                "q": "Où se situe la chlorophylle ?",
                "choix": [
                    "Dans les chloroplastes",
                    "Dans le noyau",
                    "Dans la paroi osseuse",
                    "Dans le sang"
                ],
                "bon": 0,
                "explication": "Dans les chloroplastes des cellules végétales."
            },
            {
                "q": "Quel facteur est indispensable à la photosynthèse ?",
                "choix": [
                    "La lumière",
                    "Le sel",
                    "L'obscurité",
                    "Le sucre"
                ],
                "bon": 0,
                "explication": "Sans lumière, pas de photosynthèse."
            },
            {
                "q": "Quel organisme est hétérotrophe ?",
                "choix": [
                    "Un chêne",
                    "Un chat",
                    "Une algue verte",
                    "Un blé"
                ],
                "bon": 1,
                "explication": "L'animal doit consommer d'autres êtres vivants."
            },
            {
                "q": "Que prélève une plante par ses racines ?",
                "choix": [
                    "Eau et sels minéraux",
                    "Lumière",
                    "O₂ atmosphérique uniquement",
                    "Chlorophylle"
                ],
                "bon": 0,
                "explication": "Eau et ions minéraux."
            },
            {
                "q": "La respiration végétale a lieu…",
                "choix": [
                    "uniquement le jour",
                    "uniquement la nuit",
                    "jour et nuit",
                    "jamais"
                ],
                "bon": 2,
                "explication": "La respiration cellulaire est continue."
            },
            {
                "q": "Quel test met en évidence l'amidon ?",
                "choix": [
                    "Eau iodée",
                    "Eau de chaux",
                    "Bandelette pH",
                    "Aimant"
                ],
                "bon": 0,
                "explication": "L'eau iodée bleuit/noircit au contact de l'amidon."
            },
            {
                "q": "Pourquoi une plante d'intérieur s'oriente-t-elle vers la fenêtre ?",
                "choix": [
                    "Phototropisme / recherche de lumière",
                    "Gravité",
                    "Sécheresse",
                    "Magnétisme"
                ],
                "bon": 0,
                "explication": "Elle optimise la captation lumineuse."
            },
            {
                "q": "Quel est le rôle principal des stomates ?",
                "choix": [
                    "Réguler les échanges gazeux et la transpiration",
                    "Fabriquer l'ADN",
                    "Pomper la sève brute",
                    "Fixer l'azote"
                ],
                "bon": 0,
                "explication": "Ouvertures microscopiques de l'épiderme."
            }
        ],
        "quiz": [
            [
                "Les végétaux chlorophylliens sont autotrophes.",
                true,
                "Ils synthétisent leur matière organique."
            ],
            [
                "Les champignons réalisent la photosynthèse.",
                false,
                "Ils n'ont pas de chlorophylle."
            ],
            [
                "L'eau est nécessaire à la photosynthèse.",
                true,
                "Réactif indispensable."
            ],
            [
                "La photosynthèse produit du dioxygène.",
                true,
                "Libéré dans l'atmosphère."
            ],
            [
                "Les plantes ne respirent jamais.",
                false,
                "Elles respirent en permanence."
            ],
            [
                "La chlorophylle absorbe surtout le vert.",
                false,
                "Elle le réfléchit principalement, d'où la couleur verte."
            ],
            [
                "Les racines absorbent l'eau du sol.",
                true,
                "Par les poils absorbants."
            ],
            [
                "La sève élaborée circule vers les organes.",
                true,
                "Elle distribue les sucres."
            ],
            [
                "La lumière est inutile pour la croissance du blé.",
                false,
                "Elle est essentielle."
            ],
            [
                "Le CO₂ est un gaz minéral.",
                true,
                "Carbone inorganique."
            ]
        ]
    },
    "maths_1re_derivees": {
        "matiere": "Maths",
        "niveau": "1re",
        "icone": "📈",
        "titre": "Dérivation, tangente et étude de variations",
        "resume": "Nombre dérivé, formules de dérivation, équation de tangente et lien signe de f' / variations de f.",
        "video": "",
        "cours": [
            {
                "titre": "1. Nombre dérivé et tangente",
                "texte": "f'(a) est le coefficient directeur de la tangente à Cf au point d'abscisse a. L'équation réduite est y = f'(a)(x - a) + f(a).",
                "exemple": "f(x) = x², f'(2) = 4, f(2) = 4 -> tangente y = 4(x - 2) + 4 = 4x - 4.",
                "piege": "Confondre f(a) et f'(a)."
            },
            {
                "titre": "2. Formules usuelles et variations",
                "texte": "(k)' = 0, (x)' = 1, (x^n)' = n·x^(n-1), (1/x)' = -1/x², (√x)' = 1/(2√x). Si f' > 0 sur un intervalle, f est strictement croissante.",
                "exemple": "(3x² - 4x + 5)' = 6x - 4.",
                "piege": "Oublier que le signe de f' donne les variations de f, pas les valeurs de f."
            }
        ],
        "cartes": [
            [
                "Dérivée d'une constante k ?",
                "0."
            ],
            [
                "Dérivée de x² ?",
                "2x."
            ],
            [
                "Dérivée de x³ ?",
                "3x²."
            ],
            [
                "Dérivée de 1/x ?",
                "-1/x²."
            ],
            [
                "Dérivée de √x ?",
                "1/(2√x)."
            ],
            [
                "Équation de la tangente en a ?",
                "y = f'(a)(x - a) + f(a)."
            ],
            [
                "Si f' >= 0 sur I, alors f est…",
                "Croissante sur I."
            ],
            [
                "Si f' <= 0 sur I, alors f est…",
                "Décroissante sur I."
            ],
            [
                "Dérivée de u + v ?",
                "u' + v'."
            ],
            [
                "Dérivée de k·u ?",
                "k·u'."
            ],
            [
                "[Dérivation 1re · Vérif #11] Quelle est la réponse exacte à : Dérivée d'une constante k ?",
                "0."
            ],
            [
                "[Dérivation 1re · Flash #12] Complète / retiens : 2x.",
                "Question associée : Dérivée de x² ?"
            ],
            [
                "[Dérivation 1re · Repère #13] Résume en une phrase : Dérivée de x³ ?",
                "3x²."
            ],
            [
                "[Dérivation 1re · Vérif #14] Quelle est la réponse exacte à : Dérivée de 1/x ?",
                "-1/x²."
            ],
            [
                "[Dérivation 1re · Flash #15] Complète / retiens : 1/(2√x).",
                "Question associée : Dérivée de √x ?"
            ],
            [
                "[Dérivation 1re · Repère #16] Résume en une phrase : Équation de la tangente en a ?",
                "y = f'(a)(x - a) + f(a)."
            ],
            [
                "[Dérivation 1re · Vérif #17] Quelle est la réponse exacte à : Si f' >= 0 sur I, alors f est…",
                "Croissante sur I."
            ],
            [
                "[Dérivation 1re · Flash #18] Complète / retiens : Décroissante sur I.",
                "Question associée : Si f' <= 0 sur I, alors f est…"
            ],
            [
                "[Dérivation 1re · Repère #19] Résume en une phrase : Dérivée de u + v ?",
                "u' + v'."
            ],
            [
                "[Dérivation 1re · Vérif #20] Quelle est la réponse exacte à : Dérivée de k·u ?",
                "k·u'."
            ],
            [
                "[Dérivation 1re · Flash #21] Complète / retiens : 0.",
                "Question associée : Dérivée d'une constante k ?"
            ],
            [
                "[Dérivation 1re · Repère #22] Résume en une phrase : Dérivée de x² ?",
                "2x."
            ],
            [
                "[Dérivation 1re · Vérif #23] Quelle est la réponse exacte à : Dérivée de x³ ?",
                "3x²."
            ],
            [
                "[Dérivation 1re · Flash #24] Complète / retiens : -1/x².",
                "Question associée : Dérivée de 1/x ?"
            ],
            [
                "[Dérivation 1re · Repère #25] Résume en une phrase : Dérivée de √x ?",
                "1/(2√x)."
            ],
            [
                "[Dérivation 1re · Vérif #26] Quelle est la réponse exacte à : Équation de la tangente en a ?",
                "y = f'(a)(x - a) + f(a)."
            ],
            [
                "[Dérivation 1re · Flash #27] Complète / retiens : Croissante sur I.",
                "Question associée : Si f' >= 0 sur I, alors f est…"
            ],
            [
                "[Dérivation 1re · Repère #28] Résume en une phrase : Si f' <= 0 sur I, alors f est…",
                "Décroissante sur I."
            ],
            [
                "[Dérivation 1re · Vérif #29] Quelle est la réponse exacte à : Dérivée de u + v ?",
                "u' + v'."
            ],
            [
                "[Dérivation 1re · Flash #30] Complète / retiens : k·u'.",
                "Question associée : Dérivée de k·u ?"
            ]
        ],
        "qcm": [
            {
                "q": "Dérivée de f(x) = x³ ?",
                "choix": [
                    "3x²",
                    "x²",
                    "3x",
                    "x³"
                ],
                "bon": 0,
                "explication": "(x^n)' = n·x^(n-1)."
            },
            {
                "q": "Dérivée de g(x) = 5x - 7 ?",
                "choix": [
                    "5",
                    "-7",
                    "5x",
                    "0"
                ],
                "bon": 0,
                "explication": "La dérivée de ax + b est a."
            },
            {
                "q": "Dérivée de h(x) = 1/x ?",
                "choix": [
                    "ln(x)",
                    "-1/x²",
                    "1/x²",
                    "-x"
                ],
                "bon": 1,
                "explication": "Formule de référence."
            },
            {
                "q": "Dérivée de √x sur ]0 ; +∞[ ?",
                "choix": [
                    "1/√x",
                    "1/(2√x)",
                    "2√x",
                    "-1/(2√x)"
                ],
                "bon": 1,
                "explication": "Formule de référence."
            },
            {
                "q": "Si f'(x) = 0 sur [a ; b], alors f est…",
                "choix": [
                    "constante",
                    "strictement croissante",
                    "négative",
                    "nulle"
                ],
                "bon": 0,
                "explication": "Dérivée nulle sur un intervalle => fonction constante."
            },
            {
                "q": "Que vaut (4x²)' ?",
                "choix": [
                    "8x",
                    "4x",
                    "8x²",
                    "2x"
                ],
                "bon": 0,
                "explication": "4 × 2x = 8x."
            },
            {
                "q": "Coefficient directeur de la tangente en a ?",
                "choix": [
                    "f(a)",
                    "f'(a)",
                    "a",
                    "0"
                ],
                "bon": 1,
                "explication": "Définition du nombre dérivé."
            },
            {
                "q": "Dérivée de u·v ?",
                "choix": [
                    "u'v'",
                    "u'v + uv'",
                    "u'v - uv'",
                    "(uv)'"
                ],
                "bon": 1,
                "explication": "Règle du produit."
            },
            {
                "q": "Si f' change de signe du + au - en a, f admet…",
                "choix": [
                    "un minimum local",
                    "un maximum local",
                    "une asymptote",
                    "rien"
                ],
                "bon": 1,
                "explication": "Croissante puis décroissante => maximum local."
            },
            {
                "q": "Dérivée de -2x⁴ ?",
                "choix": [
                    "-8x³",
                    "8x³",
                    "-2x³",
                    "-6x³"
                ],
                "bon": 0,
                "explication": "-2 × 4x³ = -8x³."
            }
        ],
        "quiz": [
            [
                "La dérivée d'une constante vaut 0.",
                true,
                "Une constante ne varie pas."
            ],
            [
                "La dérivée de x² est x.",
                false,
                "C'est 2x."
            ],
            [
                "f'(a) est la pente de la tangente en a.",
                true,
                "Interprétation graphique."
            ],
            [
                "Si f'(x) < 0, f est croissante.",
                false,
                "Elle est décroissante."
            ],
            [
                "(u + v)' = u' + v'.",
                true,
                "Linéarité de la dérivation."
            ],
            [
                "√x est dérivable en 0.",
                false,
                "Elle n'est pas dérivable en 0."
            ],
            [
                "La dérivée de 7x est 7.",
                true,
                "Fonction linéaire."
            ],
            [
                "Un extremum implique forcément f'(a) = 0 si f est dérivable.",
                true,
                "Condition nécessaire sur un ouvert."
            ],
            [
                "(1/x)' = 1/x².",
                false,
                "C'est -1/x²."
            ],
            [
                "On peut dériver une fonction non continue.",
                false,
                "La dérivabilité implique la continuité."
            ]
        ]
    },
    "philo_tle_conscience": {
        "matiere": "Philosophie",
        "niveau": "Terminale",
        "icone": "💭",
        "titre": "La conscience, le sujet et l'inconscient",
        "resume": "Cogito cartésien, intentionnalité, inconscient freudien, liberté et responsabilité morale.",
        "video": "",
        "cours": [
            {
                "titre": "1. Conscience et cogito",
                "texte": "Descartes fonde la certitude sur le cogito (« Je pense, donc je suis »). La conscience réflexive permet le retour sur soi.",
                "exemple": "Douter de tout prouve encore que l'on doute, donc que l'on pense.",
                "piege": "Confondre conscience psychologique (perception) et conscience morale (jugement du bien/mal)."
            },
            {
                "titre": "2. L'inconscient freudien",
                "texte": "Freud montre que le moi n'est pas maître dans sa propre maison : rêves, lapsus et symptômes révèlent des désirs refoulés.",
                "exemple": "Le lapsus révèle un conflit psychique inconscient.",
                "piege": "Réduire l'inconscient à une excuse supprimant toute responsabilité."
            }
        ],
        "cartes": [
            [
                "Auteur du cogito ?",
                "Descartes."
            ],
            [
                "Concept central de Husserl ?",
                "L'intentionnalité (toute conscience est conscience de quelque chose)."
            ],
            [
                "Fondateur de la psychanalyse ?",
                "Sigmund Freud."
            ],
            [
                "Trois instances chez Freud ?",
                "Ça, Moi, Surmoi."
            ],
            [
                "Qu'est-ce que le refoulement ?",
                "Mécanisme qui maintient des représentations dans l'inconscient."
            ],
            [
                "Qu'est-ce qu'un lapsus ?",
                "Erreur de parole révélatrice d'un conflit inconscient."
            ],
            [
                "Conscience morale ?",
                "Capacité à juger ses actes selon le bien et le mal."
            ],
            [
                "Critique d'Alain sur l'inconscient ?",
                "C'est une 'méprise du moi sur lui-même' (refus de la thèse freudienne)."
            ],
            [
                "Conscience immédiate ?",
                "Perception directe du monde et de soi."
            ],
            [
                "Conscience réfléchie ?",
                "Retour critique de la pensée sur elle-même."
            ],
            [
                "[Philo Conscience · Vérif #11] Quelle est la réponse exacte à : Auteur du cogito ?",
                "Descartes."
            ],
            [
                "[Philo Conscience · Flash #12] Complète / retiens : L'intentionnalité (toute conscience est conscience de quelque chose).",
                "Question associée : Concept central de Husserl ?"
            ],
            [
                "[Philo Conscience · Repère #13] Résume en une phrase : Fondateur de la psychanalyse ?",
                "Sigmund Freud."
            ],
            [
                "[Philo Conscience · Vérif #14] Quelle est la réponse exacte à : Trois instances chez Freud ?",
                "Ça, Moi, Surmoi."
            ],
            [
                "[Philo Conscience · Flash #15] Complète / retiens : Mécanisme qui maintient des représentations dans l'inconscient.",
                "Question associée : Qu'est-ce que le refoulement ?"
            ],
            [
                "[Philo Conscience · Repère #16] Résume en une phrase : Qu'est-ce qu'un lapsus ?",
                "Erreur de parole révélatrice d'un conflit inconscient."
            ],
            [
                "[Philo Conscience · Vérif #17] Quelle est la réponse exacte à : Conscience morale ?",
                "Capacité à juger ses actes selon le bien et le mal."
            ],
            [
                "[Philo Conscience · Flash #18] Complète / retiens : C'est une 'méprise du moi sur lui-même' (refus de la thèse freudienne).",
                "Question associée : Critique d'Alain sur l'inconscient ?"
            ],
            [
                "[Philo Conscience · Repère #19] Résume en une phrase : Conscience immédiate ?",
                "Perception directe du monde et de soi."
            ],
            [
                "[Philo Conscience · Vérif #20] Quelle est la réponse exacte à : Conscience réfléchie ?",
                "Retour critique de la pensée sur elle-même."
            ],
            [
                "[Philo Conscience · Flash #21] Complète / retiens : Descartes.",
                "Question associée : Auteur du cogito ?"
            ],
            [
                "[Philo Conscience · Repère #22] Résume en une phrase : Concept central de Husserl ?",
                "L'intentionnalité (toute conscience est conscience de quelque chose)."
            ],
            [
                "[Philo Conscience · Vérif #23] Quelle est la réponse exacte à : Fondateur de la psychanalyse ?",
                "Sigmund Freud."
            ],
            [
                "[Philo Conscience · Flash #24] Complète / retiens : Ça, Moi, Surmoi.",
                "Question associée : Trois instances chez Freud ?"
            ],
            [
                "[Philo Conscience · Repère #25] Résume en une phrase : Qu'est-ce que le refoulement ?",
                "Mécanisme qui maintient des représentations dans l'inconscient."
            ],
            [
                "[Philo Conscience · Vérif #26] Quelle est la réponse exacte à : Qu'est-ce qu'un lapsus ?",
                "Erreur de parole révélatrice d'un conflit inconscient."
            ],
            [
                "[Philo Conscience · Flash #27] Complète / retiens : Capacité à juger ses actes selon le bien et le mal.",
                "Question associée : Conscience morale ?"
            ],
            [
                "[Philo Conscience · Repère #28] Résume en une phrase : Critique d'Alain sur l'inconscient ?",
                "C'est une 'méprise du moi sur lui-même' (refus de la thèse freudienne)."
            ],
            [
                "[Philo Conscience · Vérif #29] Quelle est la réponse exacte à : Conscience immédiate ?",
                "Perception directe du monde et de soi."
            ],
            [
                "[Philo Conscience · Flash #30] Complète / retiens : Retour critique de la pensée sur elle-même.",
                "Question associée : Conscience réfléchie ?"
            ]
        ],
        "qcm": [
            {
                "q": "Qui est l'auteur de « Je pense, donc je suis » ?",
                "choix": [
                    "Kant",
                    "Descartes",
                    "Spinoza",
                    "Hume"
                ],
                "bon": 1,
                "explication": "Discours de la méthode / Méditations."
            },
            {
                "q": "Comment Husserl caractérise-t-il la conscience ?",
                "choix": [
                    "Comme une boîte vide",
                    "Par l'intentionnalité",
                    "Comme un réflexe",
                    "Comme un rêve"
                ],
                "bon": 1,
                "explication": "Toute conscience vise un objet."
            },
            {
                "q": "Quelle instance freudienne représente les interdits moraux ?",
                "choix": [
                    "Le Ça",
                    "Le Surmoi",
                    "L'Égoïsme",
                    "La pulsion"
                ],
                "bon": 1,
                "explication": "Le Surmoi intériorise les normes et interdits."
            },
            {
                "q": "Quel phénomène Freud analyse-t-il dans Psychopathologie de la vie quotidienne ?",
                "choix": [
                    "Les lapsus et actes manqués",
                    "Les marées",
                    "La gravitation",
                    "La syntaxe"
                ],
                "bon": 0,
                "explication": "Signes d'un compromis inconscient."
            },
            {
                "q": "Quel philosophe rejette l'hypothèse de l'inconscient freudien ?",
                "choix": [
                    "Alain",
                    "Freud",
                    "Ricœur",
                    "Jung"
                ],
                "bon": 0,
                "explication": "Alain défend une conception volontariste de la conscience."
            },
            {
                "q": "Qu'est-ce que la mauvaise foi selon Sartre ?",
                "choix": [
                    "Un mensonge aux autres",
                    "Un mensonge à soi-même pour fuir sa liberté",
                    "Une maladie",
                    "Un syllogisme"
                ],
                "bon": 1,
                "explication": "Refus d'assumer sa responsabilité."
            },
            {
                "q": "La conscience de soi garantit-elle la connaissance de soi ?",
                "choix": [
                    "Oui toujours",
                    "Non, illusions et biais persistent",
                    "Uniquement en rêve",
                    "Jamais"
                ],
                "bon": 1,
                "explication": "L'introspection peut être trompeuse."
            },
            {
                "q": "Quel est le rôle du doute méthodique cartésien ?",
                "choix": [
                    "Détruire la vérité",
                    "Trouver un fondement indubitable",
                    "Amuser le lecteur",
                    "Éviter de raisonner"
                ],
                "bon": 1,
                "explication": "C'est un instrument de méthode."
            },
            {
                "q": "Que désigne le « Ça » ?",
                "choix": [
                    "Le pôle pulsionnel inconscient",
                    "La raison pure",
                    "La loi morale",
                    "La mémoire"
                ],
                "bon": 0,
                "explication": "Réservoir des pulsions."
            },
            {
                "q": "En dissertation, que faut-il faire face à un sujet en « … n'est-il que … ? » ?",
                "choix": [
                    "Répondre par oui ou non",
                    "Nuancer, distinguer les sens et discuter les limites",
                    "Recopier le cours",
                    "Éviter les exemples"
                ],
                "bon": 1,
                "explication": "La dialectique et la précision conceptuelle sont essentielles."
            }
        ],
        "quiz": [
            [
                "Pour Descartes, le cogito résiste au doute hyperbolique.",
                true,
                "Tant que je doute, j'existe."
            ],
            [
                "Freud affirme que le Moi est pleinement maître de lui-même.",
                false,
                "C'est précisément la formule qu'il critique."
            ],
            [
                "Le Surmoi agit comme une censure morale.",
                true,
                "Issu de l'éducation et des interdits."
            ],
            [
                "L'intentionnalité signifie que la conscience est vide.",
                false,
                "Elle est toujours tournée vers quelque chose."
            ],
            [
                "Le rêve est pour Freud une voie d'accès à l'inconscient.",
                true,
                "L'interprétation des rêves."
            ],
            [
                "La conscience morale est identique à la mémoire.",
                false,
                "Elle porte sur l'évaluation éthique."
            ],
            [
                "Un acte manqué est un hasard sans signification pour Freud.",
                false,
                "Il a un sens symptomatique."
            ],
            [
                "Le doute sceptique vise la même fin que le doute cartésien.",
                false,
                "Le sceptique suspend son jugement ; Descartes cherche un fondement."
            ],
            [
                "La liberté suppose une forme de réflexivité.",
                true,
                "Pouvoir délibérer."
            ],
            [
                "L'inconscient supprime toute notion de responsabilité juridique.",
                false,
                "Le droit distingue troubles graves et responsabilité."
            ]
        ]
    }
}

def normaliser_matiere(valeur: str) -> str:
    cle = (valeur or "").strip().lower()
    return MATIERES_ALIAS.get(cle, (valeur or "Autres").strip().title())

def preparer_chapitre(item: dict) -> dict:
    mat = normaliser_matiere(item.get("matiere") or item.get("nom") or "Autres")
    chap = dict(item)
    chap["matiere"] = mat
    chap["nom"] = mat
    chap["niveau"] = str(item.get("niveau") or "3e")
    chap["icone"] = ICONES_MATIERES.get(mat, item.get("icone") or "📘")
    chap["resume"] = item.get("resume") or "Fiche de révision complète."
    chap["video"] = item.get("video") or ""
    cours_norm = []
    for c in (item.get("cours") or []):
        if isinstance(c, dict):
            cours_norm.append({
                "titre": c.get("titre") or "Point de cours",
                "texte": c.get("texte") or "",
                "exemple": c.get("exemple") or "",
                "piege": c.get("piege") or "",
            })
        else:
            cours_norm.append({"titre": "Point de cours", "texte": str(c), "exemple": "", "piege": ""})
    chap["cours"] = cours_norm
    qcm_norm = []
    for q in (item.get("qcm") or []):
        if isinstance(q, dict):
            qcm_norm.append({
                "q": q.get("q") or q.get("question") or "",
                "choix": list(q.get("choix") or []),
                "bon": int(q.get("bon", q.get("reponse", 0))),
                "explication": q.get("explication") or "Vérifie la règle du cours.",
            })
        elif isinstance(q, (list, tuple)) and len(q) >= 3:
            qcm_norm.append({
                "q": q[0],
                "choix": list(q[1]),
                "bon": int(q[2]),
                "explication": q[3] if len(q) > 3 else "Vérifie la règle du cours.",
            })
    chap["qcm"] = qcm_norm
    cartes_norm = []
    for card in (item.get("cartes") or []):
        if isinstance(card, (list, tuple)) and len(card) >= 2:
            cartes_norm.append([str(card[0]), str(card[1])])
    chap["cartes"] = cartes_norm
    quiz_norm = []
    for qz in (item.get("quiz") or []):
        if isinstance(qz, (list, tuple)) and len(qz) >= 2:
            quiz_norm.append([str(qz[0]), bool(qz[1]), str(qz[2]) if len(qz) > 2 else ""])
    chap["quiz"] = quiz_norm
    return chap

for _k, _v in list(MATIERES.items()):
    MATIERES[_k] = preparer_chapitre(_v)

_contenu_dir = Path(__file__).with_name("contenu")
if _contenu_dir.exists():
    for _f in sorted(_contenu_dir.rglob("*.json")):
        try:
            _data = json.loads(_f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(_data, dict):
            for _k, _v in _data.items():
                if isinstance(_v, dict):
                    MATIERES[_k] = preparer_chapitre(_v)

OURS = Markup("""<svg viewBox="0 0 100 100" width="{t}" height="{t}" role="img" aria-label="Ours StudyBear">
<defs><linearGradient id="sbFur" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#c68b59"/><stop offset="100%" stop-color="#7c4d2b"/></linearGradient></defs>
<circle cx="23" cy="25" r="17" fill="#7c4d2b"/><circle cx="77" cy="25" r="17" fill="#7c4d2b"/>
<circle cx="23" cy="25" r="8.5" fill="#f3cfb0"/><circle cx="77" cy="25" r="8.5" fill="#f3cfb0"/>
<circle cx="50" cy="55" r="38" fill="url(#sbFur)"/><ellipse cx="50" cy="69" rx="20" ry="15.5" fill="#f8e5d2"/>
<circle cx="35" cy="48" r="5.2" fill="#231710"/><circle cx="65" cy="48" r="5.2" fill="#231710"/>
<circle cx="36.8" cy="46.2" r="1.7" fill="#fff"/><circle cx="66.8" cy="46.2" r="1.7" fill="#fff"/>
<ellipse cx="50" cy="62" rx="8.2" ry="5.5" fill="#231710"/>
<path d="M40 73q10 9 20 0" stroke="#231710" stroke-width="3.2" fill="none" stroke-linecap="round"/></svg>""")

PAGE = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="StudyBear">
<meta name="theme-color" content="#7c4d2b">
<link rel="manifest" href="/manifest.json">
<title>StudyBear</title>
<style>
:root{
  --bg:#f6f1ea;--surface:#ffffff;--surface-2:#fbf7f2;--ink:#1f1916;--muted:#675d55;
  --accent:#7c4d2b;--accent-2:#d97736;--ok:#1f7a4c;--err:#b9382f;--border:#e7ddd2;
  --shadow:0 10px 30px rgba(31,25,22,.07);
}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI",sans-serif;background:radial-gradient(circle at top,#efe5d8 0%,var(--bg) 55%);color:var(--ink);-webkit-font-smoothing:antialiased}
main{max-width:780px;margin:auto;padding:18px 16px calc(36px + env(safe-area-inset-bottom))}
header{display:flex;align-items:center;gap:12px;background:rgba(255,255,255,.86);backdrop-filter:blur(14px);border:1px solid var(--border);border-radius:22px;padding:12px 16px;box-shadow:var(--shadow);position:sticky;top:10px;z-index:20}
header a{display:flex;align-items:center;gap:10px;text-decoration:none;color:inherit;font-weight:800;font-size:1.35rem;margin-right:auto;letter-spacing:-.02em}
.puce{display:inline-flex;align-items:center;gap:6px;background:var(--surface-2);border:1px solid var(--border);border-radius:999px;padding:6px 12px;font-size:.82rem;font-weight:700;color:var(--ink);text-decoration:none}
.hero{background:linear-gradient(135deg,#fff 0%,#f7efe5 100%);border:1px solid var(--border);border-radius:28px;padding:28px 22px;margin:16px 0;box-shadow:var(--shadow);text-align:center}
.hero h1{margin:10px 0 6px;font-size:2rem;letter-spacing:-.03em}
.hero p{margin:0;color:var(--muted);font-size:1rem}
.grid-niveaux{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px;margin:14px 0}
.carte{display:block;background:var(--surface);border:1px solid var(--border);border-radius:22px;padding:18px 20px;margin:12px 0;box-shadow:var(--shadow);text-decoration:none;color:inherit;line-height:1.55;transition:transform .16s ease,border-color .16s ease}
.carte:hover{transform:translateY(-2px);border-color:#cbb7a3}
.meta{color:var(--muted);font-size:.9rem;margin-top:4px}
.encadre{background:#f5f9f6;border:1px solid #cde3d5;border-left:4px solid var(--ok);padding:12px 14px;border-radius:14px;margin-top:12px;font-size:.94rem}
.piege{background:#fdf3f2;border:1px solid #f2cbc7;border-left:4px solid var(--err);padding:12px 14px;border-radius:14px;margin-top:10px;font-size:.93rem}
button,.bouton{display:block;width:100%;border:0;border-radius:16px;padding:14px 16px;margin:8px 0;font:700 .98rem inherit;background:var(--accent);color:#fff;text-align:center;text-decoration:none;cursor:pointer;transition:opacity .15s ease}
button:hover,.bouton:hover{opacity:.94}
button.secondaire{background:var(--surface-2);color:var(--ink);border:1px solid var(--border)}
input,select,textarea{width:100%;padding:12px 14px;margin:6px 0 12px;border:1.5px solid var(--border);border-radius:14px;font:inherit;background:#fff;color:var(--ink)}
button.choix{background:#fff;color:var(--ink);border:1.5px solid var(--border);text-align:left}
button.juste{background:var(--ok);color:#fff;text-align:left}
button.faux{background:var(--err);color:#fff;text-align:left}
nav{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}
nav button{width:auto;flex:1 1 110px;background:var(--surface);color:var(--ink);border:1px solid var(--border);padding:11px 12px;font-size:.9rem}
nav button.actif{background:var(--accent);color:#fff;border-color:var(--accent)}
.flash{min-height:200px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;font-size:1.22rem;cursor:pointer;user-select:none}
.barre{height:8px;background:var(--border);border-radius:999px;overflow:hidden;margin:10px 0 14px}
.barre>div{height:100%;background:linear-gradient(90deg,var(--accent),var(--accent-2));transition:width .25s ease}
iframe{width:100%;aspect-ratio:16/9;border:0;border-radius:18px}
</style></head><body><main>
<header><a href="/">{{ ours(40) }} StudyBear</a>
<a class="puce" href="/orientation">🧭 Orientation</a>
<span class="puce" id="reste">{% if premium %}⭐ Illimité{% else %}{{ reste }} essais{% endif %}</span></header>
{{ contenu }}
</main></body></html>"""

ACCUEIL = ""
