"""Equivalent of Figure 2 of Crucitti, Latora & Porta (2006), for the four centralities."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from centralities.distributions import N_EXTREMES, Fit, ccdf

PAPER_EXTENT_KM2 = 2.59  # 1 square mile

MEASURES = {
    "betweenness": "Betweenness $C^B$",
    "closeness": "Closeness $C^C$ (10$^{-3}$/m)",
    "straightness": "Straightness $C^S$",
    "information": "Information $C^I$",
}
COLUMNS = {"self-organized": "Villes auto-organisées", "planned": "Villes planifiées"}

INK, INK_SECONDARY, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
# One (colour, marker) list per column, so that no two cities share a colour.
STYLES = {
    "self-organized": [("#257de0", "o"), ("#f47230", "^")],
    "planned": [("#00b894", "o"), ("#6a4ce2", "^")],
}
RC = {
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
    "font.size": 8,
    "mathtext.fontset": "dejavusans",
    "pdf.fonttype": 42,
}


@dataclass(frozen=True)
class CityResult:
    """Centralities of one city and the curves to draw, keyed by measure."""

    name: str
    morphology_type: str
    table: pd.DataFrame
    fits: Mapping[str, Fit]


def _number(value: float) -> str:
    """Format a number with 3 significant digits and a decimal comma."""
    if 0 < abs(value) < 1e-3:
        mantissa, exponent = f"{value:.2e}".split("e")
        return rf"{mantissa.replace('.', ',')}×10$^{{{int(exponent)}}}$"
    return f"{value:.3g}".replace(".", ",")


def _decimal_comma(factor: float = 1) -> FuncFormatter:
    """Format linear ticks, multiplied by ``factor``, with a decimal comma."""
    return FuncFormatter(lambda value, _: f"{value * factor:.3g}".replace(".", ","))


def _fit_label(city: str, fit: Fit) -> str:
    """Describe a fitted curve for the legend; an asterisk flags a fragile fit."""
    text = {
        "exponential": f"exponentielle, $s$ = {_number(fit.parameter)}",
        "gaussian": rf"gaussienne, $\sigma$ = {_number(fit.parameter)}",
        "power_law": rf"loi de puissance, $\gamma$ = {_number(fit.parameter)}",
        "normal": rf"normale, $\mu$ = {_number(fit.location)}, $\sigma$ = {_number(fit.parameter)}",
    }[fit.model]
    return f"{city} : {text}{' *' if fit.extremes_dominate else ''}"


def _annotate_isolated_extremes(ax: Axes, values: np.ndarray) -> None:
    """Point out the largest nodes when a gap of a factor 2 separates them from the rest."""
    x, p = ccdf(values)
    if x.size <= N_EXTREMES or x[-N_EXTREMES] < 2 * x[-N_EXTREMES - 1]:
        return
    ax.annotate(
        f"{N_EXTREMES} nœuds extrêmes\n(conservés)",
        xy=(x[-N_EXTREMES], p[-N_EXTREMES]),
        xytext=(2, 20),
        textcoords="offset points",
        ha="right",
        fontsize=7,
        color=INK_SECONDARY,
        arrowprops={"arrowstyle": "-", "color": INK_SECONDARY, "linewidth": 0.7},
    )


def _draw_panel(ax: Axes, measure: str, cities: Sequence[CityResult], styles: Sequence) -> None:
    """Draw the empirical CCDFs as markers and the fitted curves as dashed lines."""
    n_max = max(len(city.table) for city in cities)
    for city, (color, marker) in zip(cities, styles, strict=True):
        values = city.table[measure].to_numpy()
        ax.plot(
            *ccdf(values), marker, color=color, markersize=3, markeredgewidth=0, label=city.name
        )
    for city, (color, _) in zip(cities, styles, strict=True):
        fit = city.fits[measure]
        if fit.model == "power_law":
            x = np.geomspace(fit.x_min, fit.x_max, 300)
        else:
            x = np.linspace(fit.x_min, fit.x_max, 300)
        ax.plot(
            x,
            fit.predict(x),
            color=tuple(0.55 * channel for channel in to_rgb(color)),
            linewidth=1.5,
            dashes=(4, 2),
            label=_fit_label(city.name, fit),
        )
    if measure in ("betweenness", "information"):
        ax.set_yscale("log")
        ax.set_ylim(0.6 / n_max, 1.6)
    if any(city.fits[measure].model == "power_law" for city in cities):
        ax.set_xscale("log")
        for city in cities:
            _annotate_isolated_extremes(ax, city.table[measure].to_numpy())
    else:
        ax.xaxis.set_major_formatter(_decimal_comma(1e3 if measure == "closeness" else 1))
    if ax.get_yscale() == "linear":
        ax.yaxis.set_major_formatter(_decimal_comma())

    ax.set_xlabel(MEASURES[measure], color=INK)
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(AXIS)
    ax.tick_params(which="both", color=AXIS, labelcolor=INK_SECONDARY)


def _footnote(extent_km2: float) -> str:
    """List the conventions and the known departures from the paper."""
    extent = f"{extent_km2:.1f}".replace(".", ",")
    paper_extent = f"{PAPER_EXTENT_KM2:.1f}".replace(".", ",")
    return (
        "P(C) : part des nœuds de centralité supérieure ou égale à C. Points : données ; "
        "tirets : courbes ajustées, tracées sur leur plage d'ajustement.\n"
        f"* Ajustement fragile : retirer les {N_EXTREMES} nœuds les plus centraux changerait "
        "son paramètre de plus de 10 %. Aucun nœud n'a été retiré.\n"
        "Écarts à Crucitti et al. (2006) : quatre mesures tracées, contre deux dans l'article "
        "(betweenness et information) ;\n"
        f"emprise de {extent} km² par ville, contre 1 mile² ({paper_extent} km²) ; autres villes ; "
        "modèle théorique non reproduit.\n"
        "Betweenness et information : formes de l'article. Closeness et straightness : loi "
        "normale, notre choix.\n"
        "Méthode d'ajustement non précisée par l'article (préprint) : la nôtre reste à "
        "confronter à la version publiée."
    )


def plot_fig2(cities: Sequence[CityResult], extent_km2: float) -> Figure:
    """Return a grid of panels: one row per measure, one column per city type.

    Scales follow the paper: log-linear for betweenness and planned information,
    log-log for self-organized information. The paper shows no closeness or
    straightness panel; those use linear scales. Both columns share the x range
    except for information, whose scales differ.
    """
    with mpl.rc_context(RC):
        figure = Figure(figsize=(7.4, 10.4), facecolor="white")
        axes = figure.subplots(len(MEASURES), len(COLUMNS))
        for column, (morphology, title) in enumerate(COLUMNS.items()):
            group = [city for city in cities if city.morphology_type == morphology]
            axes[0, column].set_title(title, fontsize=10, fontweight="bold", color=INK, pad=36)
            for row, measure in enumerate(MEASURES):
                _draw_panel(axes[row, column], measure, group, STYLES[morphology])
        for row, measure in enumerate(MEASURES):
            axes[row, 0].set_ylabel("P(C)", color=INK)
            if measure != "information":
                axes[row, 1].sharex(axes[row, 0])
                axes[row, 0].autoscale(axis="x")
            for ax in axes[row]:
                # Above the panel, so that it never hides data: cities, then their fits.
                ax.legend(
                    loc="lower left",
                    bbox_to_anchor=(-0.02, 1.0),
                    ncols=2,
                    fontsize=6.8,
                    labelcolor=INK,
                    frameon=False,
                    borderpad=0.2,
                    columnspacing=1.2,
                )
        figure.text(0.02, 0.008, _footnote(extent_km2), fontsize=6.8, color=INK_SECONDARY)
        figure.tight_layout(rect=(0, 0.085, 1, 1), h_pad=1.2, w_pad=1.5)
        # Text is laid out when drawn, so draw once while the style is active.
        figure.canvas.draw()
    return figure


def save_figure(figure: Figure, stem: Path) -> list[Path]:
    """Save the figure as ``<stem>.png`` (300 dpi) and ``<stem>.pdf``."""
    stem.parent.mkdir(parents=True, exist_ok=True)
    paths = [stem.with_suffix(".png"), stem.with_suffix(".pdf")]
    with mpl.rc_context(RC):
        figure.savefig(paths[0], dpi=300)
        figure.savefig(paths[1], metadata={"CreationDate": None})
    return paths
