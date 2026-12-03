"""Étape 5 - Visualisation : diagramme en bâtons divergent + tableau de bord.

Un bâton = un individu.
  - partie au-dessus de l'axe : score IPS (bleu)
  - partie sous l'axe         : score ASTRE (rouge hachuré)
  - étiquette « x% ASTRE » / « x% IPS » : filière prédite et fiabilité.

Chaque visualisation est produite avec son tableau de scores (points gagnés
par individu et par hypothèse) : voir `generer_sorties`.
"""
import base64
import html
from pathlib import Path
from typing import BinaryIO

import matplotlib
matplotlib.use("Agg")  # rendu sans fenêtre
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

from .indicateurs import EGALITE, INDETERMINE, exporter_tableau_scores, tableau_scores

HAUT, BAS = "IPS", "ASTRE"
COULEURS = {"IPS": "#257de0", "ASTRE": "#ec4647"}
ENCRE, ENCRE_SECONDAIRE, GRILLE = "#1f1f1f", "#6b6b6b", "#e6e6e6"


def _etiquette(ind: dict) -> str:
    if ind["prediction"] == INDETERMINE:
        return "?"
    if ind["prediction"] == EGALITE:
        return "50/50"
    return f"{ind['fiabilite']:.0f}% {ind['prediction']}"


def tracer(indicateurs: dict, destination: Path | BinaryIO, dpi: int = 150) -> None:
    """Diagramme en bâtons divergent, écrit dans un fichier ou un flux binaire."""
    individus = indicateurs["individus"]
    n = len(individus)
    x = list(range(n))
    haut = [i[f"score_{HAUT}"] for i in individus]
    bas = [-i[f"score_{BAS}"] for i in individus]

    largeur_fig = max(8, min(0.55 * n + 2, 40))
    plt.rcParams["hatch.color"] = "white"
    fig, ax = plt.subplots(figsize=(largeur_fig, 6.5), dpi=dpi)
    largeur = 0.6

    ax.bar(x, haut, largeur, color=COULEURS[HAUT], edgecolor="white", linewidth=1, zorder=3)
    ax.bar(x, bas, largeur, color=COULEURS[BAS], edgecolor="white", linewidth=1,
           hatch="///", zorder=3)

    ax.axhline(0, color=ENCRE, linewidth=1.2, zorder=4)
    # Avec des D.I modifiés à la main, un score peut dépasser 100 % : l'axe suit.
    borne = max(100, *(abs(v) for v in haut + bas)) if n else 100
    ax.set_ylim(-borne * 1.18, borne * 1.18)
    ax.set_xlim(-0.7, n - 0.3)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{abs(v):.0f}%"))
    pas = 25 if borne <= 100 else 50
    ax.set_yticks(range(-int(borne // pas) * pas, int(borne // pas) * pas + 1, pas))
    ax.grid(axis="y", color=GRILLE, linewidth=0.8, zorder=0)
    for cote in ("top", "right", "bottom"):
        ax.spines[cote].set_visible(False)
    ax.spines["left"].set_color(GRILLE)
    ax.tick_params(colors=ENCRE_SECONDAIRE, length=0)

    rotation = 90 if n > 20 else 0
    ax.set_xticks(x)
    ax.set_xticklabels([i["id"] for i in individus], rotation=rotation, fontsize=8)
    ax.tick_params(axis="x", pad=4)
    # les identifiants passent en bas du graphique, sous les bâtons ASTRE
    ax.xaxis.set_ticks_position("bottom")

    # Étiquettes de prédiction, à l'extrémité du bâton de la filière gagnante
    for xi, ind, h, b in zip(x, individus, haut, bas):
        texte = _etiquette(ind)
        if ind["prediction"] == BAS:
            y, va = b - 3, "top"
        else:
            y, va = max(h, 0) + 3, "bottom"
        ax.text(xi, y, texte, ha="center", va=va, fontsize=8 if n <= 20 else 7,
                rotation=rotation, color=ENCRE,
                fontweight="bold" if ind["prediction"] in (HAUT, BAS) else "normal")

    ax.text(-0.02, 0.97, f"↑ {HAUT}", transform=ax.transAxes, ha="right", va="top",
            fontsize=12, fontweight="bold", color=ENCRE)
    ax.text(-0.02, 0.03, f"↓ {BAS}", transform=ax.transAxes, ha="right", va="bottom",
            fontsize=12, fontweight="bold", color=ENCRE)

    ax.set_title("Prédiction de filière par individu", loc="left", fontsize=14,
                 color=ENCRE, pad=28)
    ax.text(0, 1.02, f"Score de chaque filière (0–100 %) et fiabilité de la prédiction · "
                     f"{n} individus", transform=ax.transAxes, fontsize=9, color=ENCRE_SECONDAIRE)
    ax.legend(handles=[Patch(facecolor=COULEURS[HAUT], label=f"Score {HAUT}"),
                       Patch(facecolor=COULEURS[BAS], hatch="///", edgecolor="white",
                             label=f"Score {BAS}")],
              loc="upper right", bbox_to_anchor=(1, 1.1), ncol=2, frameon=False, fontsize=9)

    fig.tight_layout()
    fig.savefig(destination, format="png", facecolor="white")
    plt.close(fig)


def _fmt_points(v: float) -> str:
    return "·" if v == 0 else f"{v:+.1f}".replace("-", "−")


def tracer_tableau_scores(indicateurs: dict, destination: Path | BinaryIO, dpi: int = 150) -> None:
    """Tableau de scores en image : points gagnés par individu et par hypothèse.

    Points négatifs (rouge) = vers ASTRE, positifs (bleu) = vers IPS, « · » = non vérifiée.
    """
    filieres = indicateurs["filieres"]
    hyps = indicateurs["hypotheses"]
    lignes = tableau_scores(indicateurs)

    entetes = ["Individu", *[f"{h['id']}\n{h['filiere']} {h['di']:g}%" for h in hyps],
               *[f"Score\n{f}" for f in filieres], "Bilan", "Prédiction"]
    cellules = [[l["id"], *[_fmt_points(l["points"][h["id"]]) for h in hyps],
                 *[f"{l[f'score_{f}']:g} %" for f in filieres],
                 _fmt_points(l["bilan"]) if l["bilan"] else "0",
                 _etiquette({"prediction": l["prediction"], "fiabilite": l["fiabilite"]})]
                for l in lignes]

    fond_filiere = {BAS: "#fde4e4", HAUT: "#deebfb"}
    couleurs = []
    for l in lignes:
        rang = ["white"]
        rang += [fond_filiere.get(h["filiere"], "#eee") if l["points"][h["id"]] else "white" for h in hyps]
        rang += ["#f6f6f6"] * len(filieres)
        rang += [fond_filiere[BAS] if l["bilan"] < 0 else fond_filiere[HAUT] if l["bilan"] > 0 else "white"]
        rang += [fond_filiere.get(l["prediction"], "white")]
        couleurs.append(rang)

    n = max(len(lignes), 1)
    fig, ax = plt.subplots(figsize=(1.0 * len(entetes) + 1, 0.32 * n + 1.6), dpi=dpi)
    ax.axis("off")
    table = ax.table(cellText=cellules or [[""] * len(entetes)], colLabels=entetes,
                     cellColours=couleurs or None, loc="upper center", cellLoc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 1.25)
    for (r, _), cell in table.get_celld().items():
        cell.set_edgecolor(GRILLE)
        if r == 0:
            cell.set_text_props(fontweight="bold", color=ENCRE)
            cell.set_facecolor("#f0f0f0")
            cell.set_height(cell.get_height() * 1.8)
    ax.set_title("Points gagnés par hypothèse (− vers ASTRE, + vers IPS, · non vérifiée)",
                 loc="left", fontsize=11, color=ENCRE)
    fig.savefig(destination, format="png", facecolor="white", bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)


def generer_sorties(indicateurs: dict, dossier: Path, dpi: int = 150) -> dict[str, Path]:
    """Visualisation PNG + tableau de scores (CSV et PNG), toujours produits ensemble."""
    dossier.mkdir(parents=True, exist_ok=True)
    chemins = {
        "visualisation": dossier / "visualisation.png",
        "tableau_csv": dossier / "tableau_scores.csv",
        "tableau_png": dossier / "tableau_scores.png",
    }
    tracer(indicateurs, chemins["visualisation"], dpi)
    exporter_tableau_scores(indicateurs, chemins["tableau_csv"])
    tracer_tableau_scores(indicateurs, chemins["tableau_png"], dpi)
    return chemins


def tableau_de_bord(indicateurs: dict, chemin_png: Path, chemin_html: Path) -> None:
    """Page HTML autonome (image intégrée) : chiffres clés + graphique + tableaux."""
    img = base64.b64encode(chemin_png.read_bytes()).decode()
    e = html.escape
    rep = indicateurs["repartition"]
    fiab = indicateurs["fiabilite_moyenne"]

    tuiles = "".join(
        f'<div class="tuile"><span>{e(lib)}</span><strong>{e(val)}</strong></div>'
        for lib, val in [
            ("Individus", str(indicateurs["effectif_total"])),
            ("Prédits ASTRE", f'{rep["ASTRE"]["effectif"]} ({rep["ASTRE"]["pourcentage"]} %)'),
            ("Prédits IPS", f'{rep["IPS"]["effectif"]} ({rep["IPS"]["pourcentage"]} %)'),
            ("Égalité / indéterminé", str(rep[EGALITE]["effectif"] + rep[INDETERMINE]["effectif"])),
            ("Fiabilité moyenne", f"{fiab} %" if fiab is not None else "—"),
        ])

    lignes_h = "".join(
        f"<tr><td>{e(h['id'])}</td><td>{e(h['libelle'])}</td><td>{e(h['filiere'])}</td>"
        f"<td>{h['coeff']:g}/5</td><td>{h['di']} %</td><td>{h['effectif']} ({h['pourcentage']} %)</td></tr>"
        for h in indicateurs["hypotheses"])

    lignes_i = "".join(
        f"<tr><td>{e(i['id'])}</td><td>{i['score_ASTRE']} %</td><td>{i['score_IPS']} %</td>"
        f"<td><b>{e(i['prediction'])}</b></td><td>{i['fiabilite']} %</td>"
        f"<td>{e(' '.join(i['hypotheses_verifiees']) or '—')}</td></tr>"
        for i in indicateurs["individus"])

    hyps = indicateurs["hypotheses"]
    tete_s = ("<tr><th>Individu</th>" + "".join(
        f"<th>{e(h['id'])}<br><small>{e(h['filiere'])} {h['di']:g} %</small></th>" for h in hyps)
        + "<th>Bilan</th><th>Prédiction</th></tr>")

    def _cellule(v: float) -> str:
        classe = "astre" if v < 0 else "ips" if v > 0 else "nul"
        return f'<td class="{classe}">{e(_fmt_points(v))}</td>'

    lignes_s = "".join(
        f"<tr><td>{e(l['id'])}</td>" + "".join(_cellule(l["points"][h["id"]]) for h in hyps)
        + _cellule(l["bilan"]) + f"<td><b>{e(_etiquette(l))}</b></td></tr>"
        for l in tableau_scores(indicateurs))

    page = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Prédiction ASTRE / IPS</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 0; padding: 24px 16px; background: #fafafa; color: #1f1f1f; }}
  main {{ max-width: 1200px; margin: auto; }}
  h1 {{ font-size: 1.5rem; margin: 0 0 4px; }}
  p.sous {{ color: #6b6b6b; margin: 0 0 20px; }}
  .tuiles {{ display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 20px; }}
  .tuile {{ background: #fff; border: 1px solid #e6e6e6; border-radius: 8px; padding: 12px 16px; flex: 1 1 160px; }}
  .tuile span {{ display: block; font-size: .8rem; color: #6b6b6b; }}
  .tuile strong {{ font-size: 1.4rem; }}
  .carte {{ background: #fff; border: 1px solid #e6e6e6; border-radius: 8px; padding: 16px; margin-bottom: 20px; overflow-x: auto; }}
  .carte img {{ max-width: 100%; }}
  table {{ border-collapse: collapse; width: 100%; font-size: .9rem; }}
  th, td {{ text-align: left; padding: 6px 10px; border-bottom: 1px solid #eee; }}
  th {{ color: #6b6b6b; font-weight: 600; }}
  h2 {{ font-size: 1.1rem; margin: 0 0 10px; }}
  td.astre {{ background: #fde4e4; color: #a32020; }}
  td.ips {{ background: #deebfb; color: #14508f; }}
  td.nul {{ color: #bbb; }}
  .scores td, .scores th {{ text-align: center; }}
</style></head>
<body><main>
<h1>Prédiction de filière : ASTRE ou IPS</h1>
<p class="sous">Fiabilité = score de la filière prédite / (score ASTRE + score IPS).</p>
<div class="tuiles">{tuiles}</div>
<div class="carte"><img src="data:image/png;base64,{img}" alt="Diagramme en bâtons divergent des scores ASTRE et IPS par individu"></div>
<div class="carte"><h2>Hypothèses</h2><table>
<tr><th>N°</th><th>Hypothèse</th><th>Filière</th><th>Coeff</th><th>D.I</th><th>Vérifiée chez</th></tr>{lignes_h}</table></div>
<div class="carte"><h2>Tableau de scores : points gagnés par hypothèse</h2>
<p class="sous">− = points vers ASTRE, + = points vers IPS, · = hypothèse non vérifiée. Bilan = somme des points.</p>
<table class="scores">{tete_s}{lignes_s}</table></div>
<div class="carte"><h2>Détail par individu</h2><table>
<tr><th>Individu</th><th>Score ASTRE</th><th>Score IPS</th><th>Prédiction</th><th>Fiabilité</th><th>Hypothèses vérifiées</th></tr>{lignes_i}</table></div>
</main></body></html>"""
    chemin_html.write_text(page, encoding="utf-8")
