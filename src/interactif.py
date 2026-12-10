"""Vue interactive : faire varier les D.I et comparer deux versions en temps réel.

Petit serveur web local (bibliothèque standard uniquement). La page envoie les
D.I choisis sur les camemberts (un par filière, toujours à 100 %), le serveur relance le moteur Python sur les
individus déjà lus (étapes 3 et 4), puis redessine le PNG avec la même fonction
que la chaîne normale (étape 5). Le PNG affiché est donc identique à celui que
produit `python main.py`.

    python main.py reponses.csv --interactif      -> http://127.0.0.1:8000
    python main.py --interactif                    -> page vide, CSV chargé depuis la page

Bouton « Charger un fichier CSV… » : POST /api/charger, voir Session.charger().

Bouton « Enregistrer » : écrit dans indicateurs/versions/<date>_<nom>/
    visualisation.png, tableau_scores.csv, tableau_scores.png,
    indicateurs.json, predictions.csv, di.json
"""
import base64
import io
import json
import re
import tempfile
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from urllib.parse import unquote

from . import corpus, indicateurs, modele, moteur, visualisation

PAGE = Path(__file__).with_name("interactif.html")
DPI_APERCU = 100  # aperçu en direct plus léger ; l'enregistrement est en 150 dpi
TAILLE_MAX = 20 * 1024 * 1024  # fichier de réponses envoyé depuis la page : 20 Mo au plus


class Session:
    """Données chargées une seule fois : seuls les D.I changent d'un calcul à l'autre."""

    def __init__(self, individus: dict, filieres: list[str], hypotheses: list, sortie: Path,
                 source: str, questions: dict | None = None):
        self.individus = individus
        self.filieres = filieres
        self.hypotheses = hypotheses
        self.sortie = sortie
        self.source = source
        self.questions = questions  # nécessaire pour charger un nouveau fichier depuis la page

    def charger(self, nom: str, contenu: bytes) -> dict:
        """Remplace le corpus par un fichier envoyé depuis la page (CSV, JSON ou Excel).

        Refait les étapes 1 et 2 (lecture, XML commun validé par le XSD). Le fichier
        reçu n'est écrit que dans un dossier temporaire, supprimé aussitôt après lecture :
        les vraies réponses ne restent pas sur le disque. Seul indicateurs/corpus.xml est
        réécrit, comme avec la chaîne normale.
        """
        if self.questions is None:
            raise ValueError("Session créée sans les questions de la config")
        nom = Path(nom or "reponses.csv").name
        if Path(nom).suffix.lower() not in corpus.LECTEURS:
            raise ValueError(f"Format non pris en charge : {nom} "
                             f"(attendus : {', '.join(corpus.LECTEURS)})")
        if not contenu:
            raise ValueError("Fichier vide")
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / nom
            chemin.write_bytes(contenu)
            df = corpus.charger(chemin)
        self.sortie.mkdir(parents=True, exist_ok=True)
        chemin_xml = self.sortie / "corpus.xml"
        modele.construire_xml(df, self.questions, nom).write(
            chemin_xml, encoding="utf-8", xml_declaration=True)
        modele.valider(chemin_xml)
        individus = modele.lire_xml(chemin_xml)
        if not individus:
            raise ValueError("Aucune réponse dans le fichier")
        self.individus, self.source = individus, nom
        return self.etat()

    def calculer(self, di_pourcent: dict[str, float] | None) -> dict:
        di = {k: float(v) / 100 for k, v in (di_pourcent or {}).items()}
        hyps = moteur.avec_di(self.hypotheses, di)
        resultats = moteur.scorer(self.individus, self.filieres, hyps)
        return indicateurs.calculer(resultats, self.filieres, hyps)

    def etat(self) -> dict:
        return {
            "source": self.source,
            "filieres": self.filieres,
            "effectif": len(self.individus),
            "hypotheses": [{"id": h.id, "filiere": h.filiere, "libelle": h.libelle,
                            "coeff": h.coeff, "di": round(h.di * 100, 1)}
                           for h in self.hypotheses],
        }

    def apercu(self, di_pourcent: dict) -> dict:
        if not self.individus:
            raise ValueError("Aucune donnée : chargez d'abord un fichier de réponses")
        ind = self.calculer(di_pourcent)
        tampon = io.BytesIO()
        visualisation.tracer(ind, tampon, dpi=DPI_APERCU)
        return {
            "png": base64.b64encode(tampon.getvalue()).decode(),
            "repartition": ind["repartition"],
            "fiabilite_moyenne": ind["fiabilite_moyenne"],
            "hypotheses": ind["hypotheses"],
            "tableau": indicateurs.tableau_scores(ind),
        }

    def enregistrer(self, di_pourcent: dict, nom: str) -> dict:
        if not self.individus:
            raise ValueError("Aucune donnée : chargez d'abord un fichier de réponses")
        ind = self.calculer(di_pourcent)
        propre = re.sub(r"[^A-Za-z0-9_-]+", "_", nom or "").strip("_")[:40] or "version"
        dossier = self.sortie / "versions" / f"{datetime.now():%Y-%m-%d_%H%M%S}_{propre}"
        chemins = visualisation.generer_sorties(ind, dossier)
        indicateurs.exporter(ind, dossier)
        (dossier / "di.json").write_text(json.dumps(
            {h["id"]: h["di"] for h in ind["hypotheses"]}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        return {"dossier": str(dossier), "fichiers": sorted(p.name for p in dossier.iterdir()),
                "visualisation": str(chemins["visualisation"])}


def _gestionnaire(session: Session):
    class Gestionnaire(BaseHTTPRequestHandler):
        def _repondre(self, code: int, corps: bytes, type_mime: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", type_mime)
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corps)

        def _json(self, objet, code: int = 200) -> None:
            self._repondre(code, json.dumps(objet, ensure_ascii=False).encode("utf-8"),
                           "application/json; charset=utf-8")

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._repondre(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/etat":
                self._json(session.etat())
            else:
                self._json({"erreur": "introuvable"}, 404)

        def do_POST(self):
            try:
                taille = int(self.headers.get("Content-Length", 0))
                if self.path == "/api/charger":
                    if taille > TAILLE_MAX:
                        raise ValueError(f"Fichier trop lourd (plus de {TAILLE_MAX // 2**20} Mo)")
                    nom = unquote(self.headers.get("X-Nom-Fichier", "reponses.csv"))
                    self._json(session.charger(nom, self.rfile.read(taille)))
                    return
                donnees = json.loads(self.rfile.read(taille) or b"{}")
                if self.path == "/api/calculer":
                    self._json(session.apercu(donnees.get("di", {})))
                elif self.path == "/api/enregistrer":
                    self._json(session.enregistrer(donnees.get("di", {}), donnees.get("nom", "")))
                else:
                    self._json({"erreur": "introuvable"}, 404)
            except Exception as exc:  # renvoyé à la page plutôt que de couper le serveur
                self._json({"erreur": f"{type(exc).__name__} : {exc}"}, 500)

        def log_message(self, *args):  # console silencieuse
            pass

    return Gestionnaire


def _ouvrir_serveur(session: Session, port: int, essais: int = 10) -> HTTPServer:
    """Serveur sur le port demandé, ou sur le suivant libre s'il est déjà pris."""
    for p in range(port, port + essais):
        try:
            return HTTPServer(("127.0.0.1", p), _gestionnaire(session))
        except OSError:
            continue
    raise OSError(f"Aucun port libre entre {port} et {port + essais - 1} (option --port)")


def lancer(session: Session, port: int = 8000, ouvrir: bool = True) -> None:
    # Serveur mono-thread : matplotlib n'est pas prévu pour dessiner en parallèle.
    serveur = _ouvrir_serveur(session, port)
    url = f"http://127.0.0.1:{serveur.server_port}/"
    print(f"\nVue interactive : {url}  (Ctrl+C pour arrêter)")
    ouvert = False
    if ouvrir:
        try:  # navigateur par défaut du système, quel qu'il soit
            ouvert = webbrowser.open(url)
        except Exception:
            ouvert = False
    if not ouvert:
        print("Ouvrez cette adresse dans n'importe quel navigateur (Firefox, Edge, Chrome…).")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt de la vue interactive.")
    finally:
        serveur.server_close()
