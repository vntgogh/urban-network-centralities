"""The four node centralities of Crucitti, Latora & Porta (2006).

Equation numbers refer to the authors' preprint, arXiv:physics/0504163v2.

Working graph
-------------
As in the paper, graphs are undirected and valued by street length. Every
measure expects the output of :func:`to_undirected_lcc`: a connected, simple
``networkx.Graph`` with positive edge lengths in metres.

Parallel edges are merged by keeping the **shortest** one. Shortest-path lengths
are unaffected, but the longer street disappears from the graph, as does the
possibility of two equal-length parallel streets counting as two distinct paths.

Nothing here is random, except the node sample drawn by ``compute_information``
when ``max_nodes`` is given, which is fixed by ``seed``.
"""

# TODO(paper-check): the definitions were read in the arXiv preprint (v2); confirm
# that equations (1)-(5) are unchanged in the published Phys. Rev. E version.
# TODO(paper-check): the paper does not say how it treats parallel streets,
# self-loops or disconnected samples; the choices made here are ours.

from __future__ import annotations

import logging
import warnings
from collections.abc import Hashable
from typing import Any

import networkx as nx
import numpy as np
import pandas as pd
from scipy.sparse import csr_array
from scipy.sparse.csgraph import dijkstra

logger = logging.getLogger(__name__)

INFORMATION_WARN_NODES = 1500


def to_undirected_lcc(G: nx.Graph) -> tuple[nx.Graph, dict[str, Any]]:
    """Return the largest connected component as a simple undirected graph, with stats.

    Among all edges joining two nodes, in either direction, the one with the
    smallest ``length`` is kept with its attributes. Self-loops are dropped: they
    lie on no shortest path. The input graph is not modified. If several
    components tie for the largest, the first in node order is kept.
    """
    if G.number_of_nodes() == 0:
        raise ValueError("The graph is empty")

    simple = nx.Graph(**G.graph)
    simple.add_nodes_from((node, dict(data)) for node, data in G.nodes(data=True))
    for u, v, data in G.edges(data=True):
        if "length" not in data:
            raise ValueError(f"Edge ({u!r}, {v!r}) has no 'length' attribute")
        if u == v:
            continue
        if not simple.has_edge(u, v) or data["length"] < simple.edges[u, v]["length"]:
            simple.add_edge(u, v, **data)

    components = list(nx.connected_components(simple))
    lcc = simple.subgraph(max(components, key=len)).copy()
    stats = {
        "n_nodes_input": G.number_of_nodes(),
        "n_nodes_lcc": lcc.number_of_nodes(),
        "pct_nodes_kept": 100 * lcc.number_of_nodes() / G.number_of_nodes(),
        "n_components": len(components),
        "n_edges_input": G.number_of_edges(),
        "n_edges_lcc": lcc.number_of_edges(),
        "n_self_loops_removed": nx.number_of_selfloops(G),
    }
    logger.info(
        "Largest component: %d of %d nodes kept (%.1f %%), %d undirected edges",
        stats["n_nodes_lcc"],
        stats["n_nodes_input"],
        stats["pct_nodes_kept"],
        stats["n_edges_lcc"],
    )
    return lcc, stats


def _check_graph(G: nx.Graph, weight: str) -> None:
    """Reject graphs on which the measures would be undefined or silently wrong."""
    if G.is_directed() or G.is_multigraph():
        raise ValueError("Expected a simple undirected graph; use to_undirected_lcc first")
    if G.number_of_nodes() < 2:
        raise ValueError("Centralities need at least 2 nodes")
    for u, v, value in G.edges(data=weight):
        if value is None or not (np.isfinite(value) and value > 0):
            raise ValueError(f"Edge ({u!r}, {v!r}) needs a positive {weight!r}, got {value!r}")
    if not nx.is_connected(G):
        raise ValueError("The graph is not connected; use to_undirected_lcc first")


def _weight_matrix(G: nx.Graph, weight: str) -> csr_array:
    """Return the sparse symmetric matrix of edge weights, in node order."""
    return csr_array(nx.to_scipy_sparse_array(G, weight=weight, dtype=float, format="csr"))


def _euclidean_distances(G: nx.Graph) -> np.ndarray:
    """Return straight-line distances between all nodes from projected ``x``/``y``."""
    missing = [n for n, data in G.nodes(data=True) if "x" not in data or "y" not in data]
    if missing:
        raise ValueError(
            f"{len(missing)} node(s) lack 'x'/'y' coordinates, e.g. {missing[0]!r}"
        )
    xy = np.array([(data["x"], data["y"]) for _, data in G.nodes(data=True)], dtype=float)
    diff = xy[:, None, :] - xy[None, :, :]
    return np.hypot(diff[..., 0], diff[..., 1])


def _straightness_ratios(weights: csr_array, euclidean: np.ndarray) -> np.ndarray:
    """Return d_eucl / d for every pair; 0 on the diagonal and for unreachable pairs."""
    distances = dijkstra(weights, directed=False)
    np.fill_diagonal(distances, np.inf)
    return euclidean / distances


def compute_betweenness(G_lcc: nx.Graph, weight: str = "length") -> dict[Hashable, float]:
    """Betweenness C^B, eq. (2): mean share of shortest paths j-k passing through i.

    Normalised by (N-1)(N-2) over ordered pairs, endpoints excluded, so values lie
    in [0, 1]. For N = 2 the formula is undefined and 0 is returned.
    """
    # TODO(paper-check): the paper gives no tolerance for equally short paths. Here
    # ties are exact float equality, so real grids rarely produce any.
    _check_graph(G_lcc, weight)
    return nx.betweenness_centrality(G_lcc, weight=weight, normalized=True, endpoints=False)


def compute_closeness(G_lcc: nx.Graph, weight: str = "length") -> dict[Hashable, float]:
    """Closeness C^C, eq. (1): (N-1) / sum_j d_ij, the inverse mean distance, in 1/m."""
    # TODO(paper-check): C^C depends on the length unit. The paper places nodes in a
    # unit square and does not state the unit behind its values: rescale to compare.
    _check_graph(G_lcc, weight)
    return nx.closeness_centrality(G_lcc, distance=weight)


def compute_straightness(G_lcc: nx.Graph, weight: str = "length") -> dict[Hashable, float]:
    """Straightness C^S, eq. (3): mean over j of d_eucl(i, j) / d(i, j).

    ``x``/``y`` must be projected, in the same unit as ``weight``; a ``ValueError``
    is raised if they are missing. Values lie in (0, 1] in theory. OSMnx measures
    ``length`` on a sphere but projects ``x``/``y`` to UTM, so the ratio of a single
    straight street can exceed 1 by a few thousandths. It is not clipped.
    """
    _check_graph(G_lcc, weight)
    ratios = _straightness_ratios(_weight_matrix(G_lcc, weight), _euclidean_distances(G_lcc))
    values = ratios.sum(axis=1) / (len(G_lcc) - 1)
    return dict(zip(G_lcc, values.tolist(), strict=True))


def max_straightness_ratio(G_lcc: nx.Graph, weight: str = "length") -> float:
    """Return the largest d_eucl / d over all pairs: a check, as it should not exceed 1."""
    _check_graph(G_lcc, weight)
    ratios = _straightness_ratios(_weight_matrix(G_lcc, weight), _euclidean_distances(G_lcc))
    return float(ratios.max())


def compute_information(
    G_lcc: nx.Graph, weight: str = "length", max_nodes: int | None = None, seed: int = 42
) -> dict[Hashable, float]:
    """Information C^I, eq. (4): relative drop in efficiency when i is deactivated.

    C^I_i = (E[G] - E[G'_i]) / E[G], where G'_i is G without the edges incident to
    i. Efficiency, eq. (5), is the mean of d_eucl / d over ordered pairs, not of
    1 / d. Node i stays in G'_i as an isolated node, so N is unchanged, and
    unreachable pairs contribute 0. ``x``/``y`` are required.

    All shortest paths are recomputed for every node, and a warning is issued above
    ``INFORMATION_WARN_NODES`` nodes. For quick trials, ``max_nodes`` evaluates and
    returns only that many nodes, drawn uniformly without replacement with ``seed``.
    Their values are exact, as efficiency is still computed on the whole graph.
    """
    _check_graph(G_lcc, weight)
    if max_nodes is not None and max_nodes < 1:
        raise ValueError(f"max_nodes must be at least 1, got {max_nodes}")
    n = len(G_lcc)
    if n > INFORMATION_WARN_NODES and max_nodes is None:
        warnings.warn(
            f"Information centrality on {n} nodes recomputes all shortest paths {n} times "
            "and may be very slow; pass max_nodes for a quick trial",
            RuntimeWarning,
            stacklevel=2,
        )

    weights = _weight_matrix(G_lcc, weight)
    euclidean = _euclidean_distances(G_lcc)
    # The factor 1 / (N(N-1)) cancels out in the relative drop.
    total = _straightness_ratios(weights, euclidean).sum()
    if total == 0:
        raise ValueError("Efficiency is zero: all nodes share the same coordinates")

    nodes = list(G_lcc)
    selected = np.arange(n)
    if max_nodes is not None and max_nodes < n:
        rng = np.random.default_rng(seed)
        selected = np.sort(rng.choice(n, size=max_nodes, replace=False))

    result: dict[Hashable, float] = {}
    for i in selected:
        keep = np.delete(np.arange(n), i)
        remaining = _straightness_ratios(
            weights[keep][:, keep], euclidean[np.ix_(keep, keep)]
        ).sum()
        result[nodes[i]] = float((total - remaining) / total)
    return result


def compute_all_centralities(
    G_lcc: nx.Graph, weight: str = "length", max_nodes: int | None = None, seed: int = 42
) -> pd.DataFrame:
    """Return the four centralities as columns of a table indexed by node.

    ``max_nodes`` and ``seed`` only affect information, which is NaN for the nodes
    left out of the sample. The other three measures always cover every node.
    """
    table = pd.DataFrame(
        {
            "betweenness": compute_betweenness(G_lcc, weight),
            "closeness": compute_closeness(G_lcc, weight),
            "straightness": compute_straightness(G_lcc, weight),
            "information": compute_information(G_lcc, weight, max_nodes, seed),
        }
    ).reindex(list(G_lcc))
    table.index.name = "node"
    return table
