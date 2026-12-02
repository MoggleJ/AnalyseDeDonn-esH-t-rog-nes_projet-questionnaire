"""Chaîne de traitement complète : python main.py <fichier_reponses.csv> [-o dossier_sortie]

  1. Corpus         : lecture de la source (CSV, JSON, Excel)
  2. Modèle         : restructuration en XML commun + validation XSD
  3. Moteur         : application des hypothèses -> scores ASTRE / IPS
  4. Indicateurs    : prédiction, fiabilité, statistiques (JSON + CSV)
  5. Visualisation  : diagramme en bâtons (PNG) + tableau de bord (HTML)
"""
import argparse
import sys
from pathlib import Path

from src import corpus, indicateurs, modele, moteur, visualisation

RACINE = Path(__file__).resolve().parent


def executer(source: Path, sortie: Path, config: Path) -> dict:
    sortie.mkdir(parents=True, exist_ok=True)
    filieres, questions, hypotheses = moteur.charger_config(config)

    print(f"1. Corpus        : {source.name}")
    df = corpus.charger(source)
    print(f"   {len(df)} individus, {len(df.columns)} colonnes")

    print("2. Modèle         : restructuration en XML")
    chemin_xml = sortie / "corpus.xml"
    modele.construire_xml(df, questions, source.name).write(
        chemin_xml, encoding="utf-8", xml_declaration=True)
    modele.valider(chemin_xml)
    individus = modele.lire_xml(chemin_xml)

    print("3. Moteur         : calcul des scores")
    resultats = moteur.scorer(individus, filieres, hypotheses)

    print("4. Indicateurs    : prédictions et statistiques")
    ind = indicateurs.calculer(resultats, filieres, hypotheses)
    indicateurs.exporter(ind, sortie)

    print("5. Visualisation  : graphique et tableau de bord")
    png = sortie / "visualisation.png"
    visualisation.tracer(ind, png)
    visualisation.tableau_de_bord(ind, png, sortie / "tableau_de_bord.html")

    rep = ind["repartition"]
    print(f"\nRésultat : ASTRE {rep['ASTRE']['effectif']} | IPS {rep['IPS']['effectif']} | "
          f"égalité {rep['Égalité']['effectif']} | indéterminé {rep['Indéterminé']['effectif']}")
    print(f"Fichiers produits dans : {sortie}")
    return ind


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # accents corrects dans la console Windows
    p =argparse.ArgumentParser(description="Prédiction de filière ASTRE / IPS à partir du questionnaire")
    p.add_argument("source", type=Path, help="fichier de réponses (CSV, JSON ou Excel)")
    p.add_argument("-o", "--sortie", type=Path, default=RACINE / "output")
    p.add_argument("-c", "--config", type=Path, default=RACINE / "config" / "hypotheses.json")
    args = p.parse_args()
    executer(args.source, args.sortie, args.config)
