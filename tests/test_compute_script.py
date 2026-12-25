"""Offline end-to-end test of scripts/02_compute_centralities.py on a synthetic cache."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import networkx as nx
import osmnx as ox
import pandas as pd
import pytest

from centralities.osm_loader import CityConfig, cache_path

SCRIPT = Path(__file__).parents[1] / "scripts" / "02_compute_centralities.py"
CITY = CityConfig("Grid Town", "planned", lat=0.0, lon=0.0, dist_m=1000)


@pytest.fixture
def script():
    spec = importlib.util.spec_from_file_location("compute_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def cache_dir(tmp_path: Path) -> Path:
    """Cache holding a 4 x 4 grid of 100 m blocks plus one isolated node."""
    graph = nx.MultiDiGraph(crs="epsg:32631")
    for i in range(16):
        graph.add_node(i, x=100.0 * (i % 4), y=100.0 * (i // 4))
    for i in range(16):
        if i % 4 < 3:
            graph.add_edge(i, i + 1, osmid=i, length=100.0)
        if i < 12:
            graph.add_edge(i, i + 4, osmid=100 + i, length=100.0)
    graph.add_node(99, x=900.0, y=900.0)
    path = tmp_path / "raw_cache"
    path.mkdir()
    ox.save_graphml(graph, cache_path(CITY, path))
    return path


@pytest.mark.parametrize(
    ("max_nodes", "suffix", "status", "n_information"),
    [(None, "", "complete", 16), (5, "_max5", "truncated", 5)],
)
def test_process_city(
    script, cache_dir: Path, tmp_path: Path, max_nodes, suffix, status, n_information
) -> None:
    raw = cache_path(CITY, cache_dir)
    before = raw.read_bytes()

    rows = script.process_city(CITY, cache_dir, tmp_path, max_nodes, seed=42)

    table = pd.read_csv(tmp_path / f"grid-town_centralities{suffix}.csv", index_col="node")
    meta = json.loads((tmp_path / f"grid-town_meta{suffix}.json").read_text(encoding="utf-8"))
    assert len(table) == 16
    assert table.drop(columns="information").notna().all(axis=None)
    assert table["information"].count() == n_information
    assert (meta["status"], meta["n_nodes_information"]) == (status, n_information)
    assert meta["pct_nodes_kept"] == pytest.approx(100 * 16 / 17)
    assert meta["max_straightness_pair_ratio"] == pytest.approx(1.0)
    assert [row["status"] for row in rows] == ["complete"] * 3 + [status]
    assert list(cache_dir.iterdir()) == [raw]
    assert raw.read_bytes() == before
