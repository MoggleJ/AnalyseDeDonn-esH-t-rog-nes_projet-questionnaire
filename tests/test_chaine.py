from pathlib import Path

import pytest

from src.indicateurs import EGALITE, INDETERMINE, predire
from src.moteur import charger_config, scorer
from src.texte import decouper_valeurs

CONFIG = Path(__file__).resolve().parent.parent / "config" / "hypotheses.json"


@pytest.fixture(scope="module")
def config():
    return charger_config(CONFIG)


def test_decoupage_respecte_les_parentheses():
    assert decouper_valeurs("C, Web (Php, javascript, css tout ca tout ca)") == \
        ["C", "Web (Php, javascript, css tout ca tout ca)"]
    assert decouper_valeurs("") == []
    assert decouper_valeurs(None) == []


def test_di_correspond_au_tableau(config):
    _, _, hyp = config
    di = {h.id: round(h.di * 100, 1) for h in hyp}
    assert di == {"H1": 27.8, "H2": 22.2, "H3": 16.7, "H4": 22.2, "H5": 11.1,
                  "H6": 35.7, "H7": 28.6, "H8": 35.7}


@pytest.mark.parametrize("hid, reponses, attendu", [
    ("H1", ["Maths", "Eléctronique"], True),
    ("H1", ["Maths"], False),
    ("H2", ["Ubuntu"], True),
    ("H2", ["Linux Mint"], True),
    ("H2", ["Windows"], False),
    ("H4", ["C"], True),
    ("H4", ["COO"], False),
    ("H6", ["Web (Php, javascript, css tout ca tout ca)"], True),
    ("H6", ["Java"], True),
    ("H6", ["Python"], False),
    ("H5", ["Ça fait l’affaire"], True),
    ("H5", ["J'aime pas"], False),
    ("H7", ["Meta / Google / Apple"], True),
    ("H7", ["Covéa"], True),
    ("H7", ["Thalès"], False),
    ("H8", ["Jeux vidéo"], True),
    ("H3", ["Cybersécurité"], True),
])
def test_hypotheses(config, hid, reponses, attendu):
    _, _, hyp = config
    h = next(h for h in hyp if h.id == hid)
    assert h.verifiee(reponses) is attendu


def test_scores_et_prediction(config):
    filieres, _, hyp = config
    individus = {"I1": {"Q2": ["Physique"], "Q8": ["C", "Java"], "Q18": ["Ubuntu"]}}
    r = scorer(individus, filieres, hyp)[0]
    assert r["hypotheses"] == ["H1", "H2", "H4", "H6"]
    assert r["scores"]["ASTRE"] == pytest.approx(13 / 18)
    assert r["scores"]["IPS"] == pytest.approx(5 / 14)
    filiere, fiab = predire(r["scores"])
    assert filiere == "ASTRE"
    assert fiab == pytest.approx((13 / 18) / (13 / 18 + 5 / 14))


def test_cas_limites():
    assert predire({"ASTRE": 0, "IPS": 0}) == (INDETERMINE, 0.0)
    assert predire({"ASTRE": 0.3, "IPS": 0.3})[0] == EGALITE
