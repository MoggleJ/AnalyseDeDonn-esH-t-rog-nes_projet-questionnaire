"""Étape 3 - Moteur : calcul des scores à partir des hypothèses.

Pour chaque individu et chaque hypothèse vérifiée, on ajoute le D.I (degré
d'importance) de l'hypothèse au score de sa filière.

    D.I = coeff de l'hypothèse / somme des coeffs de sa filière

Ainsi chaque score est ramené entre 0 % et 100 % (data scaling), ce qui rend
ASTRE (somme des coeffs = 18) et IPS (somme = 14) comparables.
"""
from dataclasses import dataclass, field, replace
import json
from pathlib import Path

from .texte import normaliser


@dataclass
class Hypothese:
    id: str
    filiere: str
    coeff: float
    question: str
    libelle: str
    valeurs: list[str]
    contient: list[str] = field(default_factory=list)
    di: float = 0.0

    def verifiee(self, reponses: list[str]) -> bool:
        cibles = {normaliser(v) for v in self.valeurs}
        sous_chaines = [normaliser(s) for s in self.contient]
        for rep in reponses:
            r = normaliser(rep)
            # égalité exacte, ou valeur suivie d'un complément : "Web (Php, ...)" -> "web"
            if r in cibles or any(r.startswith(c + " ") or r.startswith(c + "(") for c in cibles):
                return True
            if any(s in r for s in sous_chaines):
                return True
        return False


def charger_config(chemin: str | Path) -> tuple[list[str], dict, list[Hypothese]]:
    config = json.loads(Path(chemin).read_text(encoding="utf-8"))
    filieres = config["filieres"]
    hypotheses = [Hypothese(**h) for h in config["hypotheses"]]
    for f in filieres:
        total = sum(h.coeff for h in hypotheses if h.filiere == f)
        for h in hypotheses:
            if h.filiere == f:
                h.di = h.coeff / total
    inconnues = {h.filiere for h in hypotheses} - set(filieres)
    if inconnues:
        raise ValueError(f"Filières inconnues dans les hypothèses : {inconnues}")
    return filieres, config["questions"], hypotheses


def avec_di(hypotheses: list[Hypothese], di: dict[str, float]) -> list[Hypothese]:
    """Copie des hypothèses avec des D.I imposés (fractions entre 0 et 1).

    Sert à la vue interactive : on fait varier les D.I sans toucher à la config.
    Les hypothèses absentes de `di` gardent leur D.I calculé depuis les coeffs.
    """
    return [replace(h, di=float(di.get(h.id, h.di))) for h in hypotheses]


def scorer(individus: dict[str, dict[str, list[str]]],
           filieres: list[str], hypotheses: list[Hypothese]) -> list[dict]:
    resultats = []
    for ind_id, reponses in individus.items():
        scores = {f: 0.0 for f in filieres}
        verifiees = []
        for h in hypotheses:
            if h.verifiee(reponses.get(h.question, [])):
                scores[h.filiere] += h.di
                verifiees.append(h.id)
        resultats.append({"id": ind_id, "scores": scores, "hypotheses": verifiees})
    return resultats
