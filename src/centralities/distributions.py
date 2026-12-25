"""Cumulative distributions of the centralities and the curves fitted to them.

Convention
----------
As in Crucitti, Latora & Porta (2006), the cumulative distribution P(C) is the share
of nodes whose centrality is **greater than or equal to** C (a CCDF). It starts at 1
for the smallest value and ends at 1/N for the largest, so it is never 0 and can be
drawn on a log scale. Tied nodes give a single point.

Models, with free amplitude A
-----------------------------
- ``exponential``: P(C) = A exp(-C / s)
- ``gaussian``: P(C) = A exp(-C^2 / (2 sigma^2))
- ``power_law``: P(C) = A C^(-gamma), on the cumulative distribution
- ``normal``: P(C) = 1 - Phi((C - mu) / sigma), the CCDF of a normal law

The first three are the paper's. They are fitted by ordinary least squares on
log10 P(C), one point per distinct value, so the few nodes of the tail weigh as much
as the many nodes of the body. ``normal`` uses the mean and standard deviation.
"""

# TODO(paper-check): the paper names the fitted forms but neither the fitting method
# nor the fitted range. Least squares, the free amplitude and the range are our choices.
# TODO(paper-check): the preprint's text places the power laws of C^I in panel (e) and
# the exponentials in (d), its caption the reverse. The forms themselves agree.

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import norm

SMALL_SAMPLE = 500
N_EXTREMES = 3
INFLUENCE_THRESHOLD = 0.10
PARAMETER_NAMES = {
    "exponential": "s",
    "gaussian": "sigma",
    "power_law": "gamma",
    "normal": "sigma",
}


@dataclass(frozen=True)
class Fit:
    """A fitted curve and its diagnostics.

    ``parameter`` is named by ``PARAMETER_NAMES``; ``location`` is mu for ``normal``
    and log10(A) otherwise. ``r2`` is measured on ``r2_scale``, so it can only be
    compared between fits sharing that scale and ``x_min``. ``ks`` is the largest gap
    |P_empirical - P_model| over the fitted points.

    ``parameter_without_extremes`` refits without the ``N_EXTREMES`` largest nodes. It
    is only a diagnostic: ``parameter`` always uses every node from ``x_min`` upwards.
    ``gamma_mle`` is the maximum-likelihood (Hill) exponent of a power law, which does
    not over-weight the tail.
    """

    model: str
    parameter: float
    location: float
    x_min: float
    x_max: float
    n_total: int
    n_nodes_fitted: int
    n_points: int
    r2: float
    r2_scale: str
    ks: float
    parameter_without_extremes: float
    gamma_mle: float | None

    @property
    def influence(self) -> float:
        """Relative change of the parameter when the largest nodes are left out."""
        return abs(self.parameter_without_extremes / self.parameter - 1)

    @property
    def small_sample(self) -> bool:
        """Whether the city has fewer than ``SMALL_SAMPLE`` nodes."""
        return self.n_total < SMALL_SAMPLE

    @property
    def extremes_dominate(self) -> bool:
        """Whether the ``N_EXTREMES`` largest nodes shift the parameter noticeably."""
        return self.influence > INFLUENCE_THRESHOLD

    def predict(self, x: np.ndarray) -> np.ndarray:
        """Return the modelled P(C) at ``x``."""
        return _predict(self.model, np.asarray(x, dtype=float), self.parameter, self.location)


def ccdf(values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the distinct values, ascending, and the share of nodes >= each of them."""
    data = np.asarray(values, dtype=float)
    if data.size == 0 or not np.isfinite(data).all():
        raise ValueError("Expected a non-empty array of finite values")
    x, counts = np.unique(data, return_counts=True)
    return x, np.cumsum(counts[::-1])[::-1] / data.size


def _abscissa(model: str, x: np.ndarray) -> np.ndarray:
    """Return the variable in which log10 P(C) is linear under ``model``."""
    if model == "power_law":
        return np.log10(x)
    return x if model == "exponential" else x**2


def _predict(model: str, x: np.ndarray, parameter: float, location: float) -> np.ndarray:
    """Evaluate a model from its parameter and location."""
    if model == "normal":
        return norm.sf(x, loc=location, scale=parameter)
    if model == "power_law":
        return 10**location * x**-parameter
    exponent = x / parameter if model == "exponential" else x**2 / (2 * parameter**2)
    return 10**location * np.exp(-exponent)


def _estimate(model: str, values: np.ndarray, x_min: float) -> tuple[float, float]:
    """Return (parameter, location) for the nodes from ``x_min`` upwards."""
    if model == "normal":
        return float(np.std(values)), float(np.mean(values))
    x, p = ccdf(values)
    tail = x >= x_min
    if tail.sum() < 3:
        raise ValueError(f"Too few distinct values above {x_min} to fit a curve")
    slope, intercept = np.polyfit(_abscissa(model, x[tail]), np.log10(p[tail]), 1)
    if slope >= 0:
        raise ValueError(f"No decreasing {model} fit exists for these values")
    if model == "power_law":
        return float(-slope), float(intercept)
    scale = -np.log10(np.e) / slope
    return float(scale if model == "exponential" else np.sqrt(scale / 2)), float(intercept)


def fit_ccdf(values: np.ndarray, model: str, x_min: float | None = None) -> Fit:
    """Fit ``model`` to the CCDF of ``values`` for C >= ``x_min`` (default: all nodes).

    P(C) is always normalised by the full number of nodes, whatever ``x_min``.
    """
    if model not in PARAMETER_NAMES:
        raise ValueError(f"Unknown model {model!r}, expected one of {list(PARAMETER_NAMES)}")
    data = np.sort(np.asarray(values, dtype=float))
    x, p = ccdf(data)
    if model == "normal" and x_min is not None:
        raise ValueError("The normal model describes the whole distribution; omit x_min")
    x_min = float(x[0] if x_min is None else x_min)
    if model == "power_law" and x_min <= 0:
        raise ValueError("A power law needs a positive x_min")

    parameter, location = _estimate(model, data, x_min)
    without_extremes, _ = _estimate(model, data[:-N_EXTREMES], x_min)

    tail = x >= x_min
    observed, predicted = p[tail], _predict(model, x[tail], parameter, location)
    ks = float(np.abs(observed - predicted).max())
    r2_scale = "P" if model == "normal" else "log10 P"
    if model != "normal":
        observed, predicted = np.log10(observed), np.log10(predicted)
    residual = ((observed - predicted) ** 2).sum()

    fitted = data[data >= x_min]
    return Fit(
        model=model,
        parameter=parameter,
        location=location,
        x_min=x_min,
        x_max=float(data[-1]),
        n_total=data.size,
        n_nodes_fitted=fitted.size,
        n_points=int(tail.sum()),
        r2=float(1 - residual / ((observed - observed.mean()) ** 2).sum()),
        r2_scale=r2_scale,
        ks=ks,
        parameter_without_extremes=without_extremes,
        gamma_mle=(
            float(fitted.size / np.log(fitted / x_min).sum()) if model == "power_law" else None
        ),
    )
