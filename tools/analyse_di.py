"""Fait varier les D.I sur un fichier de réponses et affiche l'effet sur les prédictions.

    python tools/analyse_di.py                     -> fichier de réponses trouvé dans data/
    python tools/analyse_di.py chemin/reponses.csv

N'affiche que des totaux (aucune réponse individuelle) : le résultat peut être
copié dans le rapport. Les D.I de la config ne sont pas modifiés.
"""
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from main import trouver_source  # noqa: E402
from src import corpus, indicateurs, modele, moteur  # noqa: E402


def charger(source: Path):
    filieres, questions, hypotheses = moteur.charger_config(RACINE / "config" / "hypotheses.json")
    df = corpus.charger(source)
    with tempfile.TemporaryDirectory() as dossier:
        xml = Path(dossier) / "corpus.xml"
        modele.construire_xml(df, questions, source.name).write(xml, encoding="utf-8", xml_declaration=True)
        individus = modele.lire_xml(xml)
    return filieres, hypotheses, individus


def calculer(filieres, hypotheses, individus, di_pourcent=None):
    hyps = moteur.avec_di(hypotheses, {k: v / 100 for k, v in (di_pourcent or {}).items()})
    return indicateurs.calculer(moteur.scorer(individus, filieres, hyps), filieres, hyps)


def predictions(r):
    return {i["id"]: i["prediction"] for i in r["individus"]}


def ligne(nom, r, ref=None):
    rep, n = r["repartition"], r["effectif_total"]
    pct = lambda k: f"{rep[k]['effectif']:>3} ({rep[k]['pourcentage']:>5} %)"
    chg = ""
    if ref is not None:
        p0, p = predictions(ref), predictions(r)
        k = sum(p[i] != p0[i] for i in p0)
        chg = f" | changent : {k:>3} ({100 * k / n:.1f} %)"
    print(f"{nom:<34} | ASTRE {pct('ASTRE')} | IPS {pct('IPS')} "
          f"| fiabilité moy. {r['fiabilite_moyenne']} %{chg}")


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else trouver_source()
    if source is None or not source.is_file():
        sys.exit("Aucun fichier de réponses : python tools/analyse_di.py chemin/vers/reponses.csv")
    filieres, hyps, individus = charger(source)
    base = calculer(filieres, hyps, individus)
    print(f"Fichier : {source.name} ({base['effectif_total']} individus)\n")

    print("Hypothèses vérifiées (config) :")
    sans = sum(1 for i in base["individus"] if not i["hypotheses_verifiees"])
    for h in base["hypotheses"]:
        print(f"  {h['id']} {h['filiere']:<5} D.I {h['di']:>5} % -> vérifiée par {h['effectif']:>3} ({h['pourcentage']} %)")
    egaux = sum(1 for i in base["individus"] if i["hypotheses_verifiees"] and i["fiabilite"] == 50.0)
    print(f"  aucune hypothèse vérifiée : {sans} (classés IPS par défaut)")
    print(f"  scores ASTRE = IPS        : {egaux} (classés IPS)\n")

    print("Réglages des D.I :")
    ids = [h.id for h in hyps]
    reglages = {
        "Config (coeff / somme filière)": {},
        "Tous les D.I égaux (12,5 %)": {i: 12.5 for i in ids},
        "Coeff / somme totale": {h.id: 100 * h.coeff / sum(x.coeff for x in hyps) for h in hyps},
        "D.I ASTRE x 1,5": {h.id: 150 * h.di for h in hyps if h.filiere == "ASTRE"},
        "D.I IPS x 1,5": {h.id: 150 * h.di for h in hyps if h.filiere == "IPS"},
    }
    for nom, di in reglages.items():
        ligne(nom, calculer(filieres, hyps, individus, di), None if not di else base)

    print("\nRetirer une hypothèse (D.I à 0), les autres inchangés :")
    for h in hyps:
        ligne(f"Sans {h.id}", calculer(filieres, hyps, individus, {h.id: 0}), base)

    print("\nD.I d'une hypothèse divisé par 2 / multiplié par 1,5 : prédictions qui changent")
    p0 = predictions(base)
    for h in hyps:
        n = [sum(p != p0[i] for i, p in predictions(calculer(filieres, hyps, individus, {h.id: f * 100 * h.di})).items())
             for f in (0.5, 1.5)]
        print(f"  {h.id} : /2 -> {n[0]:>3}   x1,5 -> {n[1]:>3}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
