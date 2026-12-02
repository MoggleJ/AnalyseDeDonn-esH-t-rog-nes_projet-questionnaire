"""Outils de normalisation du texte partagés par toutes les étapes."""
import re
import unicodedata

# Virgule qui n'est PAS à l'intérieur de parenthèses :
# "C, Web (Php, javascript, css)" -> ["C", "Web (Php, javascript, css)"]
_SEPARATEUR = re.compile(r",(?![^()]*\))|;")


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, apostrophes unifiées, espaces réduits."""
    texte = unicodedata.normalize("NFKD", str(texte))
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    texte = texte.replace("’", "'").replace("‘", "'").replace("`", "'")
    return re.sub(r"\s+", " ", texte).strip().lower()


def decouper_valeurs(reponse) -> list[str]:
    """Découpe une réponse à choix multiples en valeurs individuelles."""
    if reponse is None:
        return []
    texte = str(reponse).strip()
    if not texte or texte.lower() == "nan":
        return []
    return [v.strip() for v in _SEPARATEUR.split(texte) if v.strip()]
