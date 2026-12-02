"""Étape 2 - Modèle de données : restructuration du corpus en XML commun.

Seules les questions utilisées par les hypothèses sont conservées.
Le document produit respecte schema/questionnaire.xsd.
"""
from datetime import datetime
from pathlib import Path
import xml.etree.ElementTree as ET

import pandas as pd

from .texte import decouper_valeurs, normaliser

RACINE = Path(__file__).resolve().parent.parent
XSD = RACINE / "schema" / "questionnaire.xsd"


def associer_colonnes(colonnes: list[str], questions: dict) -> dict[str, str]:
    """Trouve, pour chaque question (Q2, Q8...), la colonne du fichier qui lui correspond."""
    correspondance = {}
    for qid, q in questions.items():
        reperes = [normaliser(r) for r in q.get("reperes", [])] + [normaliser(q["intitule"])]
        trouvees = [c for c in colonnes if any(r in normaliser(c) for r in reperes)]
        if not trouvees:
            raise ValueError(
                f"Colonne introuvable pour {qid} (« {q['intitule']} »). "
                f"Vérifiez les en-têtes du fichier ou les 'reperes' de config/hypotheses.json."
            )
        if len(trouvees) > 1:
            raise ValueError(f"Plusieurs colonnes correspondent à {qid} : {trouvees}")
        correspondance[qid] = trouvees[0]
    return correspondance


def construire_xml(df: pd.DataFrame, questions: dict, source: str) -> ET.ElementTree:
    colonnes = associer_colonnes(list(df.columns), questions)
    racine = ET.Element("corpus", source=source,
                        date=datetime.now().replace(microsecond=0).isoformat())
    largeur = max(3, len(str(len(df))))
    for i, ligne in df.iterrows():
        individu = ET.SubElement(racine, "individu", id=f"I{i + 1:0{largeur}d}")
        for qid, col in colonnes.items():
            reponse = ET.SubElement(individu, "reponse", question=qid)
            for valeur in decouper_valeurs(ligne[col]):
                ET.SubElement(reponse, "valeur").text = valeur
    arbre = ET.ElementTree(racine)
    ET.indent(arbre)
    return arbre


def valider(chemin_xml: Path) -> None:
    """Valide le XML contre le XSD (si lxml est installé)."""
    try:
        from lxml import etree
    except ImportError:
        print("  (lxml absent : validation XSD ignorée)")
        return
    schema = etree.XMLSchema(etree.parse(str(XSD)))
    doc = etree.parse(str(chemin_xml))
    if not schema.validate(doc):
        raise ValueError(f"XML non conforme au schéma :\n{schema.error_log}")


def lire_xml(chemin_xml: Path) -> dict[str, dict[str, list[str]]]:
    """Relit le modèle commun : {id_individu: {Qx: [valeurs]}}."""
    racine = ET.parse(chemin_xml).getroot()
    return {
        ind.get("id"): {
            rep.get("question"): [v.text or "" for v in rep.findall("valeur")]
            for rep in ind.findall("reponse")
        }
        for ind in racine.findall("individu")
    }
