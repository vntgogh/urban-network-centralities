"""Offline tests of the cumulative distributions, their fits and the figure."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from centralities.distributions import PARAMETER_NAMES, ccdf, fit_ccdf
from centralities.plotting_fig2 import MEASURES, CityResult, plot_fig2, save_figure

N = 1000
# Evenly spaced quantiles: synthetic samples whose CCDF is exact, without any randomness.
P = np.arange(1, N + 1) / N


def test_ccdf_counts_nodes_greater_or_equal() -> None:
    x, p = ccdf(np.array([3.0, 1.0, 1.0, 2.0]))
    np.testing.assert_array_equal(x, [1, 2, 3])
    np.testing.assert_allclose(p, [1.0, 0.5, 0.25])


@pytest.mark.parametrize("values", [[], [1.0, np.nan]])
def test_ccdf_rejects_unusable_values(values) -> None:
    with pytest.raises(ValueError, match="finite"):
        ccdf(np.array(values))


@pytest.mark.parametrize(
    ("model", "values", "expected"),
    [
        ("exponential", -0.02 * np.log(P), 0.02),
        ("gaussian", 0.05 * np.sqrt(-2 * np.log(P)), 0.05),
        ("power_law", 0.001 * P ** (-1 / 2.5), 2.5),
    ],
)
def test_fit_recovers_exact_parameters(model: str, values: np.ndarray, expected: float) -> None:
    fit = fit_ccdf(values, model)
    assert fit.parameter == pytest.approx(expected, rel=1e-6)
    assert fit.r2 == pytest.approx(1)
    assert fit.ks == pytest.approx(0, abs=1e-6)
    assert (fit.n_total, fit.n_nodes_fitted, fit.n_points) == (N, N, N)
    assert not fit.small_sample
    np.testing.assert_allclose(fit.predict(ccdf(values)[0]), ccdf(values)[1], rtol=1e-6)


def test_power_law_tail_and_maximum_likelihood_exponent() -> None:
    values = 0.001 * P ** (-1 / 2.5)
    fit = fit_ccdf(values, "power_law", x_min=float(np.median(values)))
    assert fit.n_nodes_fitted == N // 2
    assert fit.parameter == pytest.approx(2.5, rel=1e-6)
    assert fit.gamma_mle == pytest.approx(2.5, rel=0.02)


def test_normal_fit_uses_mean_and_standard_deviation() -> None:
    values = np.linspace(0.5, 0.9, 101)
    fit = fit_ccdf(values, "normal")
    assert (fit.location, fit.parameter) == pytest.approx((values.mean(), values.std()))
    assert fit.predict(np.array([values.mean()])) == pytest.approx(0.5)


def test_extremes_are_flagged_but_never_removed() -> None:
    body = -0.01 * np.log(np.arange(1, 401) / 400)
    values = np.concatenate([body, [0.4, 0.41, 0.42]])
    clean, contaminated = fit_ccdf(body, "exponential"), fit_ccdf(values, "exponential")
    assert not clean.extremes_dominate
    assert contaminated.extremes_dominate
    assert contaminated.small_sample
    assert contaminated.n_nodes_fitted == 403
    assert contaminated.x_max == 0.42


def test_fit_rejects_impossible_requests() -> None:
    with pytest.raises(ValueError, match="Unknown model"):
        fit_ccdf(P, "cauchy")
    with pytest.raises(ValueError, match="positive x_min"):
        fit_ccdf(np.append(P, 0.0), "power_law")
    with pytest.raises(ValueError, match="Too few"):
        fit_ccdf(P, "exponential", x_min=1.0)


def test_figure_has_eight_panels_and_is_saved(tmp_path: Path) -> None:
    table = pd.DataFrame({measure: 0.01 * P ** (-1 / 2.5) for measure in MEASURES})
    cities = [
        CityResult(
            name,
            morphology,
            table,
            {m: fit_ccdf(table[m].to_numpy(), model) for m in MEASURES},
        )
        for (name, morphology), model in zip(
            [("A", "self-organized"), ("B", "self-organized"), ("C", "planned"), ("D", "planned")],
            PARAMETER_NAMES,
            strict=True,
        )
    ]
    figure = plot_fig2(cities, extent_km2=4.0)
    assert len(figure.axes) == 8
    assert all(len(ax.lines) == 4 for ax in figure.axes)
    for path in save_figure(figure, tmp_path / "fig"):
        assert path.stat().st_size > 0
