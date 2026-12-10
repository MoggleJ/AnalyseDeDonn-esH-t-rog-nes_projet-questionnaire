from pathlib import Path

import pytest

from src.indicateurs import PAR_DEFAUT, calculer, predire, tableau_scores
from src.moteur import avec_di, charger_config, scorer
from src.texte import decouper_valeurs

RACINE = Path(__file__).resolve().parent.parent
CONFIG = RACINE / "config" / "hypotheses.json"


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
    assert PAR_DEFAUT == "IPS"
    assert predire({"ASTRE": 0, "IPS": 0}) == ("IPS", 0.0)  # aucune hypothèse vérifiée
    assert predire({"ASTRE": 0.3, "IPS": 0.3}) == ("IPS", 0.5)  # égalité -> IPS


def test_avec_di_modifie_les_scores_sans_toucher_a_la_config(config):
    filieres, _, hyp = config
    individus = {"I1": {"Q2": ["Physique"], "Q8": ["Java"]}}  # H1 (ASTRE) et H6 (IPS)
    modifiees = avec_di(hyp, {"H1": 0.9, "H6": 0.1})
    r = scorer(individus, filieres, modifiees)[0]
    assert r["scores"] == pytest.approx({"ASTRE": 0.9, "IPS": 0.1})
    assert next(h for h in hyp if h.id == "H1").di == pytest.approx(5 / 18)  # original intact


def test_tableau_scores_points_signes(config):
    filieres, _, hyp = config
    individus = {"I1": {"Q2": ["Physique"], "Q8": ["Java"]}, "I2": {}}
    ind = calculer(scorer(individus, filieres, hyp), filieres, hyp)
    l1, l2 = tableau_scores(ind)
    assert l1["points"]["H1"] == pytest.approx(-27.8)   # ASTRE : vers le bas
    assert l1["points"]["H6"] == pytest.approx(35.7)    # IPS : vers le haut
    assert l1["points"]["H2"] == 0.0
    assert l1["bilan"] == pytest.approx(35.7 - 27.8, abs=0.1)
    assert all(v == 0.0 for v in l2["points"].values())
    assert l2["prediction"] == "IPS" and l2["fiabilite"] == 0.0


def test_sorties_png_et_tableau(config, tmp_path):
    from src.visualisation import generer_sorties
    filieres, _, hyp = config
    ind = calculer(scorer({"I1": {"Q2": ["Physique"]}}, filieres, hyp), filieres, hyp)
    chemins = generer_sorties(ind, tmp_path)
    for p in chemins.values():
        assert p.exists() and p.stat().st_size > 0
    assert "H1 ASTRE" in chemins["tableau_csv"].read_text(encoding="utf-8-sig").splitlines()[0]


def test_vue_interactive_charge_un_csv(tmp_path):
    from src.interactif import Session
    filieres, questions, hypotheses = charger_config(CONFIG)
    session = Session({}, filieres, hypotheses, tmp_path, "aucun fichier", questions)
    assert session.etat()["effectif"] == 0
    with pytest.raises(ValueError):
        session.apercu({})  # rien à calculer sans données

    contenu = (RACINE / "data" / "exemple_reponses.csv").read_bytes()
    etat = session.charger("exemple_reponses.csv", contenu)
    assert etat["effectif"] == 15 and etat["source"] == "exemple_reponses.csv"
    assert (tmp_path / "corpus.xml").exists()
    assert session.apercu({})["repartition"]["IPS"]["effectif"] > 0
    assert list(tmp_path.iterdir()) == [tmp_path / "corpus.xml"]  # le CSV reçu n'est pas conservé

    with pytest.raises(ValueError):
        session.charger("notes.pdf", b"x")
    with pytest.raises(ValueError):
        session.charger("mauvais.csv", b"a,b\n1,2\n")
    assert session.etat()["effectif"] == 15  # un fichier refusé ne remplace pas les données


def test_source_par_defaut_prise_dans_data(tmp_path):
    import os
    from main import trouver_source
    assert trouver_source(tmp_path / "absent") is None
    assert trouver_source(tmp_path) is None
    (tmp_path / "notes.pdf").write_bytes(b"x")
    (tmp_path / "~$reponses.xlsx").write_bytes(b"x")  # fichier verrou d'Excel ignoré
    exemple = tmp_path / "exemple_reponses.csv"
    exemple.write_text("a\n")
    assert trouver_source(tmp_path) == exemple
    vrai = tmp_path / "reponses.csv"
    vrai.write_text("a\n")
    os.utime(vrai, (1, 1))  # plus ancien que l'exemple, mais un vrai fichier passe avant
    assert trouver_source(tmp_path) == vrai


def test_chaine_ecrit_les_png_dans_indicateurs(tmp_path):
    import subprocess
    import sys
    sortie = tmp_path / "indicateurs"
    r = subprocess.run([sys.executable, str(RACINE / "main.py"), str(RACINE / "data" / "exemple_reponses.csv"),
                        "-o", str(sortie)], capture_output=True, text=True, encoding="utf-8",
                       env={**__import__("os").environ, "BROWSER": ""})
    assert r.returncode == 0, r.stderr
    for nom in ("visualisation.png", "tableau_scores.png", "tableau_scores.csv",
                "indicateurs.json", "predictions.csv", "tableau_de_bord.html"):
        assert (sortie / nom).stat().st_size > 0


def test_vue_interactive_prend_le_port_suivant_si_occupe(tmp_path):
    import socket
    from src.interactif import Session, _ouvrir_serveur
    filieres, questions, hypotheses = charger_config(CONFIG)
    session = Session({}, filieres, hypotheses, tmp_path, "aucun fichier", questions)
    occupe = _ouvrir_serveur(session, 0)  # port 0 : le système en choisit un libre
    try:
        port = occupe.server_port
        autre = _ouvrir_serveur(session, port)
        assert autre.server_port != port
        autre.server_close()
    finally:
        occupe.server_close()


def test_analyse_di_sur_un_fichier():
    import subprocess
    import sys
    r = subprocess.run([sys.executable, str(RACINE / "tools" / "analyse_di.py"),
                        str(RACINE / "data" / "exemple_reponses.csv")],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    assert "Tous les D.I égaux" in r.stdout and "Sans H8" in r.stdout
