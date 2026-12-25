"""Topological audit of projected street networks."""

from __future__ import annotations

from typing import Any

import networkx as nx

from centralities.osm_loader import library_versions


def audit_graph(graph: nx.MultiDiGraph, city: str, morphology_type: str) -> dict[str, Any]:
    """Return the topological audit of a projected, directed street graph.

    ``n_edges`` counts directed edges: a two-way street counts twice.
    ``mean_degree`` is the mean of in-degree + out-degree, i.e. 2 * n_edges / n_nodes.
    ``bbox_area_km2`` is the bounding box of the nodes, from ``x``/``y`` in metres.
    """
    n_nodes = graph.number_of_nodes()
    if n_nodes == 0:
        raise ValueError(f"{city}: empty graph")

    components = [len(c) for c in nx.weakly_connected_components(graph)]
    xs = [float(x) for _, x in graph.nodes(data="x")]
    ys = [float(y) for _, y in graph.nodes(data="y")]
    return {
        "city": city,
        "morphology_type": morphology_type,
        "n_nodes": n_nodes,
        "n_edges": graph.number_of_edges(),
        "n_weakly_connected": len(components),
        "largest_wcc_ratio": max(components) / n_nodes,
        "n_self_loops": nx.number_of_selfloops(graph),
        "mean_degree": 2 * graph.number_of_edges() / n_nodes,
        "bbox_area_km2": (max(xs) - min(xs)) * (max(ys) - min(ys)) / 1e6,
        **library_versions(),
    }
