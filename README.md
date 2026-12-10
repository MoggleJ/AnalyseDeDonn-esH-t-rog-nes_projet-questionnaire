# Prédiction de filière ASTRE / IPS

Prédit, pour chaque répondant au questionnaire, s'il choisira **ASTRE** ou **IPS**, avec un pourcentage de fiabilité, en suivant la chaîne de traitement des données hétérogènes.

> **Le plus simple pour explorer les résultats : `--interactif`**
>
> ```bash
> python main.py reponses.csv --interactif
> ```
>
> Le navigateur s'ouvre sur le graphique. Vous pouvez faire varier le D.I de chaque hypothèse sur un camembert par filière (qui reste toujours à 100 %) et voir les prédictions changer en direct. Un bouton permet aussi de charger un autre fichier CSV depuis la page. Vous pouvez aussi comparer deux réglages côte à côte et enregistrer les versions qui vous intéressent (PNG et tableau de scores).

## Utilisation

```bash
pip install -r requirements.txt

python main.py                                   # ★ chaîne complète sur le fichier de réponses de data/
python main.py reponses.csv                      # chaîne complète sur ce fichier
python main.py reponses.csv --interactif         # chaîne complète + vue interactive
python main.py --interactif                      # vue interactive seule si data/ est vide : le CSV se charge depuis la page
python main.py -i --port 8080                    # vue interactive sur un autre port
python main.py -i --sans-navigateur              # n'ouvre pas de navigateur, affiche seulement l'adresse
python main.py reponses.csv -o resultats/        # autre dossier de sortie
```

Sans argument, le programme prend le fichier de réponses (CSV, JSON ou Excel) le plus récent du dossier `data/`, en préférant un vrai fichier à `exemple_reponses.csv`. **Tous les résultats, dont les PNG, sont écrits dans le dossier `indicateurs/`** (créé au besoin). La chaîne n'a besoin d'aucun navigateur : les images sont dessinées par matplotlib.

## Vue interactive : `--interactif` (ou `-i`)

Après avoir exécuté la chaîne et écrit les fichiers dans `indicateurs/`, `--interactif` lance un petit serveur local (`http://127.0.0.1:8000`, `--port` pour en changer) et ouvre le navigateur par défaut, quel qu'il soit (Firefox, Edge, Chrome…). Si aucun ne s'ouvre, l'adresse est affichée dans la console : copiez-la dans un navigateur. Si le port est déjà pris, le suivant libre est utilisé. Appuyez sur Ctrl+C pour l'arrêter.

**Utilisation typique** : chargez un CSV si besoin, réglez les camemberts, comparez avec la référence A, cliquez sur « Figer B comme référence A », recommencez, puis enregistrez les versions retenues.

- **Données** : le bouton « Charger un fichier CSV… » remplace le corpus (CSV, JSON ou Excel, 20 Mo au plus). Le fichier refait les étapes 1 et 2 (lecture, XML validé par le XSD), puis A et B sont recalculées. Le fichier reçu n'est lu que dans un dossier temporaire et n'est pas conservé ; seul `indicateurs/corpus.xml` est réécrit.
- **Camemberts D.I** : un par filière, une part par hypothèse. Faire glisser une poignée blanche (ou les flèches du clavier, Maj pour 5 %) déplace la frontière entre deux parts voisines : ce que l'une gagne, l'autre le perd, et la filière reste à 100 %. Une valeur tapée à la main est prise sur les autres hypothèses de la filière, en gardant leurs proportions. La **version B** (en cours) est recalculée et redessinée en direct, avec le même moteur et la même fonction de tracé que la chaîne normale.
- **Version A** (référence) : au départ ce sont les D.I de la config. « Figer B comme référence A » fige la version en cours pour la comparer à la suivante. Les deux graphiques sont côte à côte, et les écarts (effectifs, fiabilité) s'affichent sur B.
- **Changements** : la liste des individus dont la prédiction diffère entre A et B.
- **Tableau de scores** : les points gagnés par chaque individu pour chaque hypothèse, pour A ou pour B.
- **Enregistrer PNG + tableau** : écrit la version dans `indicateurs/versions/<date>_<nom>/` : `visualisation.png`, `tableau_scores.csv`, `tableau_scores.png`, `indicateurs.json`, `predictions.csv` et `di.json` (les D.I utilisés).

La config `config/hypotheses.json` n'est jamais modifiée par la vue interactive.

## Tableau de scores

Il est produit avec **chaque** PNG (chaîne normale et versions enregistrées) : `tableau_scores.csv` (Excel) et `tableau_scores.png`. Il est aussi inclus dans le tableau de bord HTML.
Une ligne par individu, une colonne par hypothèse : la valeur est le D.I gagné si l'hypothèse est vérifiée, `·` / 0 sinon. Les points sont **signés comme le graphique** : négatifs vers ASTRE (en bas), positifs vers IPS (en haut). Le **bilan** est la somme des points : s'il est négatif, l'individu penche vers ASTRE.

Formats d'entrée acceptés : CSV (séparateur détecté automatiquement), JSON, Excel.
Faire varier les D.I sur un fichier de réponses (totaux seulement, rien d'individuel) : `python tools/analyse_di.py` (fichier de `data/`) ou `python tools/analyse_di.py reponses.csv`.
Pour tester sans vraies données : `python tools/generer_exemple.py 20`, puis `python main.py data/exemple_reponses.csv`.

## Chaîne de traitement

| Étape | Module | Rôle | Produit |
|---|---|---|---|
| 1. Corpus | `src/corpus.py` | Lit la source (CSV / JSON / Excel) | DataFrame |
| 2. Modèle de données | `src/modele.py` + `schema/questionnaire.xsd` | Repère les colonnes des questions utiles (Q2, Q8, Q16, Q17, Q18, Q19), découpe les réponses multiples, restructure en XML commun et valide contre le XSD | `indicateurs/corpus.xml` |
| 3. Moteur | `src/moteur.py` | Applique les hypothèses de `config/hypotheses.json` | scores ASTRE / IPS |
| 4. Indicateurs | `src/indicateurs.py` | Prédiction, fiabilité, statistiques | `indicateurs/indicateurs.json`, `indicateurs/predictions.csv` |
| 5. Visualisation | `src/visualisation.py` | Diagramme en bâtons divergent + tableau de scores + tableau de bord | `indicateurs/visualisation.png`, `indicateurs/tableau_scores.csv`, `indicateurs/tableau_scores.png`, `indicateurs/tableau_de_bord.html` |
| (option) Vue interactive | `src/interactif.py` + `src/interactif.html` | Chargement d'un CSV, variation des D.I (camemberts), comparaison A/B, enregistrement de versions | `indicateurs/versions/…` |

## Méthode de calcul

- **D.I** (degré d'importance) d'une hypothèse = coeff / somme des coeffs de sa filière
  (ASTRE : 5+4+3+4+2 = 18 ; IPS : 5+4+5 = 14). On retrouve les valeurs du tableau : H1 = 5/18 = 28 %, H6 = 5/14 = 35,7 %…
- **Score d'une filière** = somme des D.I des hypothèses vérifiées → entre 0 % et 100 %. Les deux filières sont ainsi comparables malgré des totaux de coeffs différents (data scaling).
- **Prédiction** = filière au score le plus haut. **Fiabilité** = score gagnant / (score ASTRE + score IPS).
  Exemple : ASTRE 45 %, IPS 15 % → « 75% ASTRE ».
- Aucune hypothèse vérifiée → IPS par défaut, avec 0 % de fiabilité (étiquette « 0% IPS ») ; scores égaux → IPS aussi, avec 50 % de fiabilité (pas de « 50/50 »).

## Lire le graphique

Un bâton = un individu. Au-dessus de l'axe, le score IPS (bleu). En dessous, le score ASTRE (rouge hachuré). L'étiquette au bout du bâton gagnant donne la prédiction et sa fiabilité.

## Modifier les hypothèses

Tout est dans `config/hypotheses.json`, sans toucher au code :
- `questions.*.reperes` : morceaux de l'intitulé qui permettent de retrouver la colonne dans le CSV (insensible aux accents et à la casse) ;
- `hypotheses[*].valeurs` : réponses qui valident l'hypothèse (égalité exacte, ou début de réponse comme `Web (Php, …)`) ;
- `hypotheses[*].contient` : sous-chaînes acceptées n'importe où dans la réponse (ex. `linux`).

## Tests

```bash
python -m pytest
```
