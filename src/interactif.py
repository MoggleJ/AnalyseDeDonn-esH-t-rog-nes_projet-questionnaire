"""Vue interactive : faire varier les D.I et comparer deux versions en temps réel.

Petit serveur web local (bibliothèque standard uniquement). La page envoie les
D.I choisis avec les curseurs, le serveur relance le moteur Python sur les
individus déjà lus (étapes 3 et 4), puis redessine le PNG avec la même fonction
que la chaîne normale (étape 5). Le PNG affiché est donc identique à celui que
produit `python main.py`.

    python main.py reponses.csv --interactif      -> http://127.0.0.1:8000

Bouton « Enregistrer » : écrit dans output/versions/<date>_<nom>/
    visualisation.png, tableau_scores.csv, tableau_scores.png,
    indicateurs.json, predictions.csv, di.json
"""
import base64
import io
import json
import re
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from . import indicateurs, moteur, visualisation

PAGE = Path(__file__).with_name("interactif.html")
DPI_APERCU = 100  # aperçu en direct plus léger ; l'enregistrement est en 150 dpi


class Session:
    """Données chargées une seule fois : seuls les D.I changent d'un calcul à l'autre."""

    def __init__(self, individus: dict, filieres: list[str], hypotheses: list, sortie: Path,
                 source: str):
        self.individus = individus
        self.filieres = filieres
        self.hypotheses = hypotheses
        self.sortie = sortie
        self.source = source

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


def lancer(session: Session, port: int = 8000, ouvrir: bool = True) -> None:
    # Serveur mono-thread : matplotlib n'est pas prévu pour dessiner en parallèle.
    serveur = HTTPServer(("127.0.0.1", port), _gestionnaire(session))
    url = f"http://127.0.0.1:{port}/"
    print(f"\nVue interactive : {url}  (Ctrl+C pour arrêter)")
    if ouvrir:
        webbrowser.open(url)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt de la vue interactive.")
    finally:
        serveur.server_close()
