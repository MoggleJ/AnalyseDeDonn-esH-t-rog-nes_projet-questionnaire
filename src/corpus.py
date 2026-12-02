"""Étape 1 - Corpus : lecture des sources hétérogènes.

Chaque lecteur renvoie un DataFrame : une ligne par individu, une colonne par question
(en-têtes = intitulés des questions, tels qu'exportés par le formulaire).
"""
from pathlib import Path

import pandas as pd


def _lire_csv(chemin: Path) -> pd.DataFrame:
    for encodage in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            # sep=None : détection automatique du séparateur (",", ";", tabulation)
            return pd.read_csv(chemin, sep=None, engine="python", dtype=str, encoding=encodage)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Encodage du fichier non reconnu : {chemin}")


def _lire_json(chemin: Path) -> pd.DataFrame:
    # Liste d'objets {"intitulé question": "réponse", ...}
    return pd.read_json(chemin, dtype=str)


def _lire_excel(chemin: Path) -> pd.DataFrame:
    return pd.read_excel(chemin, dtype=str)


LECTEURS = {
    ".csv": _lire_csv,
    ".txt": _lire_csv,
    ".json": _lire_json,
    ".xlsx": _lire_excel,
    ".xls": _lire_excel,
}


def charger(chemin: str | Path) -> pd.DataFrame:
    chemin = Path(chemin)
    if not chemin.exists():
        raise FileNotFoundError(chemin)
    lecteur = LECTEURS.get(chemin.suffix.lower())
    if lecteur is None:
        raise ValueError(f"Format non pris en charge : {chemin.suffix} (attendus : {', '.join(LECTEURS)})")
    df = lecteur(chemin)
    df = df.dropna(how="all")  # lignes vides éventuelles
    df.columns = [str(c).strip() for c in df.columns]
    return df.reset_index(drop=True)
