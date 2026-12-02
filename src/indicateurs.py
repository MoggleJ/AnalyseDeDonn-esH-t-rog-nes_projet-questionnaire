"""Étape 4 - Indicateurs calculés : prédiction, fiabilité, statistiques.

Fiabilité de la prédiction = score de la filière gagnante / somme des scores.
    ex. ASTRE = 45 %, IPS = 15 %  ->  ASTRE avec 45 / (45 + 15) = 75 % de fiabilité.
Aucun score -> « Indéterminé » ; égalité -> « Égalité » (50 %).
"""
import csv
import json
from pathlib import Path
from statistics import mean

INDETERMINE = "Indéterminé"
EGALITE = "Égalité"


def predire(scores: dict[str, float]) -> tuple[str, float]:
    total = sum(scores.values())
    if total == 0:
        return INDETERMINE, 0.0
    tries = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    if len(tries) > 1 and abs(tries[0][1] - tries[1][1]) < 1e-9:
        return EGALITE, tries[0][1] / total
    return tries[0][0], tries[0][1] / total


def calculer(resultats: list[dict], filieres: list[str], hypotheses) -> dict:
    individus = []
    for r in resultats:
        filiere, fiabilite = predire(r["scores"])
        individus.append({
            "id": r["id"],
            **{f"score_{f}": round(r["scores"][f] * 100, 1) for f in filieres},
            "prediction": filiere,
            "fiabilite": round(fiabilite * 100, 1),
            "hypotheses_verifiees": r["hypotheses"],
        })

    n = len(individus)
    repartition = {}
    for cat in [*filieres, EGALITE, INDETERMINE]:
        k = sum(1 for i in individus if i["prediction"] == cat)
        repartition[cat] = {"effectif": k, "pourcentage": round(100 * k / n, 1) if n else 0.0}

    frequence = []
    for h in hypotheses:
        k = sum(1 for i in individus if h.id in i["hypotheses_verifiees"])
        frequence.append({"id": h.id, "libelle": h.libelle, "filiere": h.filiere,
                          "coeff": h.coeff, "di": round(h.di * 100, 1),
                          "effectif": k, "pourcentage": round(100 * k / n, 1) if n else 0.0})

    decides = [i["fiabilite"] for i in individus if i["prediction"] in filieres]
    return {
        "filieres": filieres,
        "effectif_total": n,
        "repartition": repartition,
        "fiabilite_moyenne": round(mean(decides), 1) if decides else None,
        "scores_moyens": {f: round(mean(i[f"score_{f}"] for i in individus), 1) if n else 0.0
                          for f in filieres},
        "hypotheses": frequence,
        "individus": individus,
    }


def exporter(indicateurs: dict, dossier: Path) -> None:
    (dossier / "indicateurs.json").write_text(
        json.dumps(indicateurs, ensure_ascii=False, indent=2), encoding="utf-8")
    filieres = indicateurs["filieres"]
    with open(dossier / "predictions.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id", *[f"score_{x} (%)" for x in filieres], "prediction", "fiabilite (%)",
                    "hypotheses_verifiees"])
        for i in indicateurs["individus"]:
            w.writerow([i["id"], *[i[f"score_{x}"] for x in filieres], i["prediction"],
                        i["fiabilite"], " ".join(i["hypotheses_verifiees"])])
