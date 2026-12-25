"""Draw the equivalent of Figure 2 and export the diagnostics of the fitted curves.

Only reads the complete results of ``data/processed/``; never modifies them.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))  # lets the script run without installing the package

from centralities.distributions import (  # noqa: E402
    N_EXTREMES,
    PARAMETER_NAMES,
    SMALL_SAMPLE,
    Fit,
    fit_ccdf,
)
from centralities.osm_loader import load_config, slugify  # noqa: E402
from centralities.plotting_fig2 import CityResult, plot_fig2, save_figure  # noqa: E402

# Models fitted to each measure; the first one is drawn, the other is a comparison.
# Betweenness and information use the form the paper reports for each type of city.
MODELS = {
    ("betweenness", "self-organized"): ("exponential", "gaussian"),
    ("betweenness", "planned"): ("gaussian", "exponential"),
    ("closeness", "self-organized"): ("normal",),
    ("closeness", "planned"): ("normal",),
    ("straightness", "self-organized"): ("normal",),
    ("straightness", "planned"): ("normal",),
    ("information", "self-organized"): ("power_law", "exponential"),
    ("information", "planned"): ("exponential", "power_law"),
}


def load_results(slug: str, processed_dir: Path) -> pd.DataFrame:
    """Load the centralities of one city, refusing truncated results."""
    meta = json.loads((processed_dir / f"{slug}_meta.json").read_text(encoding="utf-8"))
    if meta["status"] != "complete":
        raise ValueError(f"{slug}: results are {meta['status']}; rerun script 02 without --max-nodes")
    return pd.read_csv(processed_dir / f"{slug}_centralities.csv", index_col="node")


def fit_measure(values: pd.Series, measure: str, model: str) -> Fit:
    """Fit one model. Information is fitted from its median, as a power law has no body."""
    x_min = float(values.median()) if measure == "information" else None
    return fit_ccdf(values.to_numpy(), model, x_min)


def describe_fit(fit: Fit) -> dict[str, Any]:
    """Return the diagnostics of a fit as table columns, warnings included."""
    warnings = []
    if fit.small_sample:
        warnings.append(f"n = {fit.n_total} < {SMALL_SAMPLE}")
    if fit.extremes_dominate:
        warnings.append(
            f"the {N_EXTREMES} largest nodes change the parameter by {100 * fit.influence:.0f} %"
        )
    return {
        "model": fit.model,
        "parameter": PARAMETER_NAMES[fit.model],
        "value": fit.parameter,
        "location": "mu" if fit.model == "normal" else "log10_A",
        "location_value": fit.location,
        "x_min": fit.x_min,
        "x_max": fit.x_max,
        "n_nodes": fit.n_total,
        "n_nodes_fitted": fit.n_nodes_fitted,
        "n_points": fit.n_points,
        "r2": fit.r2,
        "r2_scale": fit.r2_scale,
        "ks": fit.ks,
        "gamma_mle": fit.gamma_mle,
        f"value_without_top{N_EXTREMES}": fit.parameter_without_extremes,
        "small_sample": fit.small_sample,
        "extremes_dominate": fit.extremes_dominate,
        "warnings": "; ".join(warnings),
    }


def main() -> None:
    """Fit every distribution, then save the figure and the diagnostics table."""
    cities, _seed = load_config(ROOT / "configs" / "cities_pilot.yaml")
    results, rows = [], []
    for city in cities:
        table = load_results(slugify(city.name), ROOT / "data" / "processed")
        drawn: dict[str, Fit] = {}
        for (measure, morphology), models in MODELS.items():
            if morphology != city.morphology_type:
                continue
            for model in models:
                fit = fit_measure(table[measure], measure, model)
                is_drawn = model == models[0]
                if is_drawn:
                    drawn[measure] = fit
                rows.append(
                    {
                        "city": city.name,
                        "morphology_type": morphology,
                        "measure": measure,
                        "drawn": is_drawn,
                        **describe_fit(fit),
                    }
                )
        results.append(CityResult(city.name, city.morphology_type, table, drawn))

    diagnostics = pd.DataFrame(rows)
    output = ROOT / "outputs" / "tables" / "fig2_fit_diagnostics.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    diagnostics.to_csv(output, index=False)
    print(
        diagnostics[
            ["city", "measure", "model", "drawn", "parameter", "value", "r2", "ks", "warnings"]
        ].to_string(index=False, float_format="{:.3g}".format)
    )

    extent_km2 = (2 * cities[0].dist_m / 1000) ** 2
    figures = save_figure(
        plot_fig2(results, extent_km2), ROOT / "outputs" / "figures" / "fig2_centralities"
    )
    for path in (output, *figures):
        print(f"Saved: {path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
