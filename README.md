# Prédiction de filière ASTRE / IPS

Prédit, pour chaque répondant au questionnaire, s'il choisira **ASTRE** ou **IPS**, avec un pourcentage de fiabilité, en suivant la chaîne de traitement des données hétérogènes.

## Utilisation

```bash
pip install -r requirements.txt
python main.py chemin/vers/reponses.csv          # résultats dans output/
python main.py reponses.csv -o resultats/        # autre dossier de sortie
```

Formats d'entrée acceptés : CSV (séparateur détecté automatiquement), JSON, Excel.
Pour tester sans vraies données : `python tools/generer_exemple.py 20`, puis `python main.py data/exemple_reponses.csv`.

## Chaîne de traitement

| Étape | Module | Rôle | Produit |
|---|---|---|---|
| 1. Corpus | `src/corpus.py` | Lit la source (CSV / JSON / Excel) | DataFrame |
| 2. Modèle de données | `src/modele.py` + `schema/questionnaire.xsd` | Repère les colonnes des questions utiles (Q2, Q8, Q16, Q17, Q18, Q19), découpe les réponses multiples, restructure en XML commun et valide contre le XSD | `output/corpus.xml` |
| 3. Moteur | `src/moteur.py` | Applique les hypothèses de `config/hypotheses.json` | scores ASTRE / IPS |
| 4. Indicateurs | `src/indicateurs.py` | Prédiction, fiabilité, statistiques | `output/indicateurs.json`, `output/predictions.csv` |
| 5. Visualisation | `src/visualisation.py` | Diagramme en bâtons divergent + tableau de bord | `output/visualisation.png`, `output/tableau_de_bord.html` |

## Méthode de calcul

- **D.I** (degré d'importance) d'une hypothèse = coeff / somme des coeffs de sa filière
  (ASTRE : 5+4+3+4+2 = 18 ; IPS : 5+4+5 = 14). On retrouve les valeurs du tableau : H1 = 5/18 = 28 %, H6 = 5/14 = 35,7 %…
- **Score d'une filière** = somme des D.I des hypothèses vérifiées → entre 0 % et 100 %. Les deux filières sont ainsi comparables malgré des totaux de coeffs différents (data scaling).
- **Prédiction** = filière au score le plus haut. **Fiabilité** = score gagnant / (score ASTRE + score IPS).
  Exemple : ASTRE 45 %, IPS 15 % → « 75% ASTRE ».
- Aucune hypothèse vérifiée → « ? » (indéterminé) ; scores égaux → « 50/50 ».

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
