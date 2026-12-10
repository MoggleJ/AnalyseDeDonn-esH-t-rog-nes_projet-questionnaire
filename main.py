"""Chaîne de traitement complète : python main.py [fichier_reponses.csv] [-o dossier_sortie]
                                   [--interactif [--port 8000] [--sans-navigateur]]

  python main.py                  -> prend le fichier de réponses trouvé dans data/
  python main.py reponses.csv     -> ce fichier-là
  Résultats (PNG, CSV, JSON, HTML) dans le dossier indicateurs/.

  1. Corpus         : lecture de la source (CSV, JSON, Excel)
  2. Modèle         : restructuration en XML commun + validation XSD
  3. Moteur         : application des hypothèses -> scores ASTRE / IPS
  4. Indicateurs    : prédiction, fiabilité, statistiques (JSON + CSV)
  5. Visualisation  : diagramme en bâtons (PNG) + tableau de scores (CSV + PNG)
                      + tableau de bord (HTML)

Aucun navigateur n'est nécessaire pour la chaîne : les PNG sont dessinés par matplotlib.
--interactif : ouvre ensuite une vue dans le navigateur (n'importe lequel : Firefox, Edge,
Chrome…) pour faire varier les D.I
(camemberts qui restent à 100 %), charger un autre fichier de réponses, comparer deux
versions et enregistrer de nouveaux PNG (voir src/interactif.py).
"""
import argparse
import sys
from pathlib import Path

from src import corpus, indicateurs, interactif, modele, moteur, visualisation

RACINE = Path(__file__).resolve().parent
DOSSIER_DONNEES = RACINE / "data"
DOSSIER_SORTIE = RACINE / "indicateurs"
EXEMPLE = "exemple_reponses.csv"


def trouver_source(dossier: Path = DOSSIER_DONNEES) -> Path | None:
    """Fichier de réponses à utiliser quand aucun n'est donné : le plus récent de data/,
    en préférant un vrai fichier au fichier d'exemple."""
    if not dossier.is_dir():
        return None
    fichiers = [f for f in dossier.iterdir()
                if f.is_file() and f.suffix.lower() in corpus.LECTEURS and not f.name.startswith(("~$", "."))]
    if not fichiers:
        return None
    fichiers.sort(key=lambda f: (f.name != EXEMPLE, f.stat().st_mtime))
    return fichiers[-1]


def executer(source: Path, sortie: Path, config: Path) -> tuple[dict, dict]:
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

    print("5. Visualisation  : graphique, tableau de scores et tableau de bord")
    chemins = visualisation.generer_sorties(ind, sortie)
    visualisation.tableau_de_bord(ind, chemins["visualisation"], sortie / "tableau_de_bord.html")

    rep = ind["repartition"]
    print(f"\nRésultat : ASTRE {rep['ASTRE']['effectif']} | IPS {rep['IPS']['effectif']} | "
          f"égalité {rep['Égalité']['effectif']} | indéterminé {rep['Indéterminé']['effectif']}")
    print(f"Fichiers produits dans : {sortie}")
    return ind, individus


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # accents corrects dans la console Windows
    p =argparse.ArgumentParser(description="Prédiction de filière ASTRE / IPS à partir du questionnaire")
    p.add_argument("source", type=Path, nargs="?",
                   help="fichier de réponses (CSV, JSON ou Excel) ; par défaut, celui trouvé dans data/")
    p.add_argument("-o", "--sortie", type=Path, default=DOSSIER_SORTIE,
                   help="dossier des résultats (par défaut : indicateurs/)")
    p.add_argument("-c", "--config", type=Path, default=RACINE / "config" / "hypotheses.json")
    p.add_argument("-i", "--interactif", action="store_true",
                   help="ouvrir la vue interactive (variation des D.I, comparaison A/B)")
    p.add_argument("--port", type=int, default=8000, help="port de la vue interactive")
    p.add_argument("--sans-navigateur", action="store_true",
                   help="ne pas ouvrir de navigateur automatiquement (l'adresse est affichée)")
    args = p.parse_args()
    if args.source is None:
        args.source = trouver_source()
        if args.source is not None:
            print(f"Fichier de réponses pris dans data/ : {args.source.name}")
        elif not args.interactif:
            p.error("aucun fichier de réponses dans data/. Copiez-y votre CSV, ou indiquez son chemin : "
                    "python main.py chemin/vers/reponses.csv (fichier d'exemple : "
                    "python tools/generer_exemple.py 20)")
    elif not args.source.is_file():
        p.error(f"fichier introuvable : {args.source}")
    individus, nom_source = {}, "aucun fichier"
    if args.source is not None:
        _, individus = executer(args.source, args.sortie, args.config)
        nom_source = args.source.name
    if args.interactif:
        filieres, questions, hypotheses = moteur.charger_config(args.config)
        interactif.lancer(interactif.Session(individus, filieres, hypotheses, args.sortie,
                                             nom_source, questions), args.port,
                         ouvrir=not args.sans_navigateur)
