"""Étape 4 - Indicateurs calculés : prédiction, fiabilité, statistiques.

Fiabilité de la prédiction = score de la filière gagnante / somme des scores.
    ex. ASTRE = 45 %, IPS = 15 %  ->  ASTRE avec 45 / (45 + 15) = 75 % de fiabilité.
Aucune hypothèse vérifiée -> IPS par défaut, avec 0 % de fiabilité.
Scores égaux -> IPS aussi, avec 50 % de fiabilité (pas de résultat « 50/50 »).

Tableau de scores : pour chaque individu et chaque hypothèse, les points
gagnés (= D.I de l'hypothèse si elle est vérifiée, 0 sinon). Les points sont
signés comme sur le graphique : négatifs vers la 1re filière (ASTRE, en bas),
positifs vers la 2e (IPS, en haut). Le bilan est la somme de ces points.
"""
import csv
import json
from pathlib import Path
from statistics import mean

INDETERMINE = "Indéterminé"
EGALITE = "Égalité"
PAR_DEFAUT = "IPS"  # filière donnée sans hypothèse vérifiée, ou en cas d'égalité des scores


def predire(scores: dict[str, float]) -> tuple[str, float]:
    total = sum(scores.values())
    if total == 0:
        return PAR_DEFAUT, 0.0
    tries = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    if len(tries) > 1 and abs(tries[0][1] - tries[1][1]) < 1e-9:
        return PAR_DEFAUT, tries[0][1] / total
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

    # les IPS par défaut (aucune hypothèse vérifiée, fiabilité 0 %) ne comptent pas dans la moyenne
    decides = [i["fiabilite"] for i in individus if i["prediction"] in filieres and i["hypotheses_verifiees"]]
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


def signe(filiere: str, filieres: list[str]) -> int:
    """-1 pour la 1re filière (bas du graphique), +1 pour les autres (haut)."""
    return -1 if filiere == filieres[0] else 1


def tableau_scores(indicateurs: dict) -> list[dict]:
    """Une ligne par individu : points signés obtenus pour chaque hypothèse."""
    filieres = indicateurs["filieres"]
    hyps = indicateurs["hypotheses"]
    lignes = []
    for i in indicateurs["individus"]:
        verifiees = set(i["hypotheses_verifiees"])
        points = {h["id"]: (signe(h["filiere"], filieres) * h["di"] if h["id"] in verifiees else 0.0)
                  for h in hyps}
        bilan = sum(signe(f, filieres) * i[f"score_{f}"] for f in filieres)
        lignes.append({
            "id": i["id"],
            "points": points,
            **{f"score_{f}": i[f"score_{f}"] for f in filieres},
            "bilan": round(bilan, 1),
            "prediction": i["prediction"],
            "fiabilite": i["fiabilite"],
        })
    return lignes


def exporter_tableau_scores(indicateurs: dict, chemin_csv: Path) -> None:
    filieres = indicateurs["filieres"]
    hyps = indicateurs["hypotheses"]
    with open(chemin_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id",
                    *[f"{h['id']} {h['filiere']} (D.I {h['di']} %)" for h in hyps],
                    *[f"score_{x} (%)" for x in filieres],
                    f"bilan ({filieres[-1]} + / {filieres[0]} -)", "prediction", "fiabilite (%)"])
        for l in tableau_scores(indicateurs):
            w.writerow([l["id"], *[l["points"][h["id"]] for h in hyps],
                        *[l[f"score_{x}"] for x in filieres], l["bilan"],
                        l["prediction"], l["fiabilite"]])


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
