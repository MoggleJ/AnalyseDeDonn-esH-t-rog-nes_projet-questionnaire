# Contexte pour le prochain agent

## Objectif du projet

Projet étudiant (cours « Analyse de données hétérogènes ») : à partir des réponses à un questionnaire, prédire si chaque individu choisira la filière **ASTRE** ou **IPS**, avec un pourcentage de fiabilité. Le vrai choix des individus est **inconnu** : il n'y a pas de vérité terrain, donc pas d'évaluation de précision possible.

L'architecture doit suivre la « chaîne de traitement des données hétérogènes » fournie par l'enseignant, en 5 étapes :
1. Corpus (sources hétérogènes : base de données, JSON/CSV, XML, texte)
2. Modèle de données (schéma XML commun)
3. Moteur (calcul / traitement)
4. Indicateurs calculés (données numériques, statistiques, pourcentages)
5. Visualisation (graphiques → data visualisation / data scaling → tableau de bord)

Livrable visuel attendu : un **diagramme en bâtons divergent**, un bâton par individu. La partie au-dessus de l'axe représente le score IPS, la partie en dessous le score ASTRE (hachurée sur le croquis d'origine). Chaque bâton porte une étiquette du type « x% ASTRE » ou « x% IPS ».

## Préférences de l'utilisateur

- Communique en **français** : code, commentaires, README et messages de commit sont en français.
- A choisi « le langage le plus adapté et simple pour la visualisation » : **Python** (pandas + matplotlib).
- **Par défaut, il n'y a pas de données** : c'est l'utilisateur qui fournit un CSV, exporté d'un Google Form (une ligne par individu, une colonne par question, les en-têtes sont les intitulés des questions).
- Un vrai fichier de réponses existe dans le dossier parent (`../data_Questionnaire 3A (réponses).xlsx - Réponses au formulaire 1.csv`). L'utilisateur a **refusé** que l'agent le lise lors de la première session. Ne pas l'ouvrir sans son accord explicite. Le projet n'a été testé que sur des données fictives.

## Hypothèses (source : tableau fourni par l'utilisateur)

| N° | Hypothèse | Question | Filière | Coeff | D.I |
|---|---|---|---|---|---|
| H1 | Préfère la Physique ou l'Électronique | Q2 | ASTRE | 5/5 | 28 % |
| H2 | OS principal Ubuntu ou autre Linux | Q18 | ASTRE | 4/5 | 22 % |
| H3 | S'intéresse à l'Espace, la Cybersécurité ou les Robots | Q17 | ASTRE | 3/5 | 17 % |
| H4 | Langage préféré C, Rust ou Assembleur | Q8 | ASTRE | 4/5 | 22 % |
| H5 | Trouve que l'interface « fait l'affaire » | Q16 | ASTRE | 2/5 | 11 % |
| H6 | Langage préféré Java ou Web | Q8 | IPS | 5/5 | 35,7 % |
| H7 | Vise SopraSteria, Covéa, VINCI, SII ou Meta/Google/Apple | Q19 | IPS | 4/5 | 28,6 % |
| H8 | S'intéresse aux Jeux vidéo ou à la Réalité virtuelle | Q17 | IPS | 5/5 | 35,7 % |

**D.I = coeff / somme des coeffs de la filière** (ASTRE : 18, IPS : 14). C'est l'interprétation retenue, car elle reproduit exactement les valeurs du tableau. Le D.I est recalculé automatiquement à partir des coeffs, il n'est pas écrit en dur.

## Règles de calcul retenues

- Score d'une filière = somme des D.I des hypothèses vérifiées, compris entre 0 et 100 %.
- Prédiction = filière qui a le score le plus haut.
- Fiabilité = score gagnant / (score ASTRE + score IPS).
- Aucune hypothèse vérifiée → « Indéterminé » (étiquette « ? ») ; scores égaux → « Égalité » (étiquette « 50/50 »).

Ces règles ont été proposées par l'agent et n'ont pas été contestées par l'utilisateur, mais elles n'ont pas non plus été explicitement validées.

## Architecture

```
main.py                  orchestre les 5 étapes (CLI : python main.py <fichier> [-o sortie] [-c config])
config/hypotheses.json   hypothèses + repérage des colonnes (modifiable sans toucher au code)
schema/questionnaire.xsd modèle XML commun
src/texte.py             normalisation (accents, apostrophes) + découpage des réponses multiples
src/corpus.py            étape 1 : lecture CSV / JSON / Excel
src/modele.py            étape 2 : CSV -> XML (questions utiles seulement) + validation XSD (lxml, optionnelle)
src/moteur.py            étape 3 : vérification des hypothèses, scores
src/indicateurs.py       étape 4 : prédiction, fiabilité, stats -> indicateurs.json, predictions.csv
src/visualisation.py     étape 5 : visualisation.png + tableau_de_bord.html (autonome, image en base64)
tools/generer_exemple.py génère data/exemple_reponses.csv (données fictives, graine fixe)
tests/test_chaine.py     21 tests pytest
output/                  généré, ignoré par git
```

## Points délicats déjà traités

- **Découpage des réponses multiples** : on découpe aux virgules, sauf à l'intérieur des parenthèses. Par exemple, `Web (Php, javascript, css tout ca tout ca)` doit rester une seule valeur.
- **Correspondance des valeurs** : la comparaison se fait sans accents ni majuscules. Une valeur correspond par égalité exacte ou par préfixe suivi d'un espace ou d'une parenthèse (`web` correspond à `Web (Php…)`, mais `c` ne correspond pas à `COO`). Le champ `contient` permet une recherche par sous-chaîne (H2 : `linux`).
- **Fautes d'orthographe du formulaire** : `Eléctronique` et l'apostrophe typographique `’` dans l'intitulé de Q17 sont gérés par la normalisation.
- **Repérage des colonnes** : on cherche un « repère » (morceau d'intitulé normalisé) dans les en-têtes. Q19 utilise le repère `travailler apres`, pour ne pas confondre avec Q13 (« taille d'entreprise »). Si aucune colonne ne correspond, ou si plusieurs correspondent, le programme lève une erreur explicite.
- **Extensions ajoutées par l'agent**, à faire valider : H2 accepte aussi Debian, Fedora, Arch, Manjaro et Mint ; H4 accepte « ASM » ; H7 accepte « Sopra Steria » et Meta, Google ou Apple seuls.
- **Valeurs absentes des réponses possibles** : Rust, Assembleur, Linux (hors Ubuntu), SopraSteria, VINCI et SII ne figurent pas dans la liste des réponses possibles fournie par l'utilisateur. Ces hypothèses ne se déclencheront donc que partiellement sur les vraies données.

## Environnement et pièges

- Windows, Python 3.14, Git Bash. matplotlib et lxml ont été installés avec `pip --user`. `openpyxl` n'est **pas** installé : la lecture des fichiers `.xlsx` échouera tant qu'il ne l'est pas.
- Le dépôt est sur un **lecteur réseau** (`H:` = `\\e-srvdata.ensimlan.univ-lemans.fr\...`). Git refuse le dossier (« dubious ownership »). Il faut préfixer chaque commande : `git -c safe.directory=* <commande>`. La configuration Git globale n'a pas été modifiée.
- pytest ne peut pas créer son cache sur ce lecteur : c'est pour cela que `pytest.ini` désactive le cacheprovider.
- La sortie console est forcée en UTF-8 dans `main.py`, sinon les accents s'affichent mal.
- Identité Git configurée **localement** au dépôt : `praconte.samuel <praconte.samuel@gmail.com>`, choisie par l'utilisateur.
- Remote : https://github.com/MoggleJ/AnalyseDeDonn-esH-t-rog-nes_projet-questionnaire.git, branche `main`.

## Commandes utiles

```bash
python -m pytest                          # tests
python tools/generer_exemple.py 20        # données fictives
python main.py data/exemple_reponses.csv  # chaîne complète -> output/
```

## Pistes ouvertes

- Faire tourner la chaîne sur le vrai CSV, avec l'accord de l'utilisateur, et vérifier le repérage des colonnes.
- Faire valider les règles de fiabilité et les extensions des hypothèses.
- Au-delà d'environ 40 individus, les étiquettes du graphique deviennent difficiles à lire : envisager un tri par score ou un découpage en plusieurs graphiques.
- Le tableau de bord HTML est statique (pas de survol ni de filtres) : il pourrait devenir interactif si l'enseignant l'attend.
