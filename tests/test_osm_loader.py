"""Offline tests: graph audit and cache behaviour on synthetic graphs."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import networkx as nx
import osmnx as ox
import pytest

from centralities import osm_loader
from centralities.graph_checks import audit_graph
from centralities.osm_loader import CityConfig, cache_path, load_city_graph

CITY = CityConfig("São Test", "planned", lat=48.85, lon=2.35, dist_m=1000)


def test_audit_graph_on_synthetic_graph() -> None:
    """Two components, one self-loop and one parallel edge in a 2 km x 1 km box."""
    graph = nx.MultiDiGraph()
    graph.add_node(1, x=0.0, y=0.0)
    graph.add_node(2, x=2000.0, y=0.0)
    graph.add_node(3, x=2000.0, y=1000.0)
    graph.add_node(4, x=500.0, y=500.0)
    graph.add_node(5, x=600.0, y=500.0)
    graph.add_edges_from([(1, 2), (2, 1), (2, 3), (2, 3), (3, 3), (4, 5)])

    audit = audit_graph(graph, "Synthetic", "planned")

    assert audit == {
        "city": "Synthetic",
        "morphology_type": "planned",
        "n_nodes": 5,
        "n_edges": 6,
        "n_weakly_connected": 2,
        "largest_wcc_ratio": pytest.approx(0.6),
        "n_self_loops": 1,
        "mean_degree": pytest.approx(2.4),
        "bbox_area_km2": pytest.approx(2.0),
        "osmnx_version": ox.__version__,
        "networkx_version": nx.__version__,
    }


def test_audit_graph_rejects_empty_graph() -> None:
    with pytest.raises(ValueError, match="empty graph"):
        audit_graph(nx.MultiDiGraph(), "Nowhere", "planned")


def test_cache_path_depends_on_extraction_parameters(tmp_path: Path) -> None:
    path = cache_path(CITY, tmp_path)
    assert path.name.startswith("sao-test_")
    assert path == cache_path(replace(CITY, morphology_type="self-organized"), tmp_path)
    assert path != cache_path(replace(CITY, dist_m=500), tmp_path)


def test_graph_is_projected_and_downloaded_only_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = 0

    def fake_download(*_args: object, **_kwargs: object) -> nx.MultiDiGraph:
        nonlocal calls
        calls += 1
        graph = nx.MultiDiGraph(crs="epsg:4326")
        graph.add_node(1, x=2.35, y=48.85)
        graph.add_node(2, x=2.36, y=48.85)
        graph.add_edge(1, 2, osmid=1, length=731.5)
        return graph

    monkeypatch.setattr(ox, "graph_from_point", fake_download)
    first = load_city_graph(CITY, tmp_path)
    second = load_city_graph(CITY, tmp_path)

    assert calls == 1
    for graph in (first, second):
        assert ox.projection.is_projected(graph.graph["crs"])
        assert graph.edges[1, 2, 0]["length"] == pytest.approx(731.5)
        assert graph.nodes[2]["x"] - graph.nodes[1]["x"] == pytest.approx(731.5, rel=0.01)


def test_download_retries_are_bounded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0

    def broken_download(*_args: object, **_kwargs: object) -> nx.MultiDiGraph:
        nonlocal calls
        calls += 1
        raise ox._errors.InsufficientResponseError("server error")

    monkeypatch.setattr(ox, "graph_from_point", broken_download)
    monkeypatch.setattr(osm_loader, "RETRY_DELAYS_S", (0, 0))
    with pytest.raises(ox._errors.InsufficientResponseError):
        load_city_graph(CITY, tmp_path)

    assert calls == 3
    assert list(tmp_path.iterdir()) == []
