"""Offline, deterministic checks of the four centralities on small graphs."""

from __future__ import annotations

import math

import networkx as nx
import numpy as np
import pytest

from centralities import metrics
from centralities.metrics import (
    compute_all_centralities,
    compute_betweenness,
    compute_closeness,
    compute_information,
    compute_straightness,
    to_undirected_lcc,
)

STEP = 100.0


def make_grid(side: int) -> nx.Graph:
    """Square grid whose nodes are (column, row), with 100 m blocks."""
    graph = nx.grid_2d_graph(side, side)
    for column, row in graph:
        graph.nodes[column, row].update(x=column * STEP, y=row * STEP)
    nx.set_edge_attributes(graph, STEP, "length")
    return graph


def make_cycle(n: int) -> nx.Graph:
    """Regular polygon with straight sides."""
    graph = nx.cycle_graph(n)
    for i in graph:
        graph.nodes[i].update(
            x=STEP * math.cos(2 * math.pi * i / n), y=STEP * math.sin(2 * math.pi * i / n)
        )
    nx.set_edge_attributes(graph, 2 * STEP * math.sin(math.pi / n), "length")
    return graph


def make_star() -> nx.Graph:
    """Centre 0 joined to four leaves, 100 m away in the cardinal directions."""
    graph = nx.star_graph(4)
    for node, (x, y) in enumerate([(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)]):
        graph.nodes[node].update(x=x * STEP, y=y * STEP)
    nx.set_edge_attributes(graph, STEP, "length")
    return graph


def test_cycle_nodes_are_equivalent() -> None:
    table = compute_all_centralities(make_cycle(7))
    for column in table:
        np.testing.assert_allclose(table[column], table[column].iloc[0], rtol=1e-9)


def test_grid_symmetry_and_smoke_on_25_nodes() -> None:
    table = compute_all_centralities(make_grid(5))
    assert list(table.columns) == ["betweenness", "closeness", "straightness", "information"]
    assert len(table) == 25
    assert np.isfinite(table.to_numpy()).all()
    for column, row in table.index:
        for image in ((4 - column, row), (column, 4 - row), (row, column)):
            np.testing.assert_allclose(
                table.loc[[(column, row)]], table.loc[[image]], rtol=1e-9, atol=1e-12
            )


def test_grid_center_beats_corner() -> None:
    # Straightness is left out: on a grid, being central does not make routes straighter.
    table = compute_all_centralities(make_grid(5))
    center, corner = table.loc[[(2, 2)]].iloc[0], table.loc[[(0, 0)]].iloc[0]
    for column in ("betweenness", "closeness", "information"):
        assert center[column] > corner[column]


def test_star_matches_hand_computed_values() -> None:
    """Leaf-to-leaf ratios: 1 for the opposite leaf, sqrt(2)/2 for the two others."""
    table = compute_all_centralities(make_star())
    leaf_pairs = 4 * (1 + math.sqrt(2))  # ordered leaf-leaf pairs
    total = 8 + leaf_pairs  # plus the 8 ordered centre-leaf pairs, of ratio 1
    leaf_loss = 2 * (1 + 1 + math.sqrt(2))

    assert table.loc[0].to_dict() == pytest.approx(
        {"betweenness": 1, "closeness": 1 / 100, "straightness": 1, "information": 1}
    )
    for leaf in range(1, 5):
        assert table.loc[leaf].to_dict() == pytest.approx(
            {
                "betweenness": 0,
                "closeness": 4 / 700,
                "straightness": (2 + math.sqrt(2)) / 4,
                "information": leaf_loss / total,
            }
        )


def test_information_with_a_detour_matches_brute_force() -> None:
    """Compare with a direct networkx evaluation of equations (4) and (5)."""
    graph = make_grid(3)
    graph.edges[(0, 0), (0, 1)]["length"] = 250.0

    def efficiency(g: nx.Graph) -> float:
        n = len(g)
        return sum(
            math.dist((g.nodes[i]["x"], g.nodes[i]["y"]), (g.nodes[j]["x"], g.nodes[j]["y"])) / d
            for i, lengths in nx.all_pairs_dijkstra_path_length(g, weight="length")
            for j, d in lengths.items()
            if i != j
        ) / (n * (n - 1))

    expected = {}
    for node in graph:
        damaged = graph.copy()
        damaged.remove_edges_from(list(graph.edges(node)))
        expected[node] = 1 - efficiency(damaged) / efficiency(graph)
    assert compute_information(graph) == pytest.approx(expected)


def test_information_max_nodes_returns_exact_partial_result() -> None:
    graph = make_grid(4)
    full = compute_information(graph)
    sample = compute_information(graph, max_nodes=5, seed=42)
    assert len(sample) == 5
    assert sample == {node: full[node] for node in sample}
    assert sample == compute_information(graph, max_nodes=5, seed=42)
    assert list(sample) != list(graph)[:5]
    assert set(sample) != set(compute_information(graph, max_nodes=5, seed=43))
    assert compute_information(graph, max_nodes=100) == full
    with pytest.raises(ValueError, match="max_nodes"):
        compute_information(graph, max_nodes=0)


def test_information_warns_on_large_graphs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(metrics, "INFORMATION_WARN_NODES", 8)
    with pytest.warns(RuntimeWarning, match="9 nodes"):
        compute_information(make_grid(3))


@pytest.mark.parametrize("compute", [compute_straightness, compute_information])
def test_missing_coordinates_raise(compute) -> None:
    graph = make_grid(3)
    del graph.nodes[1, 1]["x"]
    with pytest.raises(ValueError, match="coordinates"):
        compute(graph)


@pytest.mark.parametrize(
    "compute",
    [compute_betweenness, compute_closeness, compute_straightness, compute_information],
)
def test_invalid_graphs_raise(compute) -> None:
    missing = make_grid(3)
    del missing.edges[(0, 0), (0, 1)]["length"]
    with pytest.raises(ValueError, match="positive 'length'"):
        compute(missing)
    with pytest.raises(ValueError, match="undirected"):
        compute(nx.MultiDiGraph(make_grid(3)))
    disconnected = make_grid(3)
    disconnected.add_node("far", x=0.0, y=0.0)
    with pytest.raises(ValueError, match="not connected"):
        compute(disconnected)


def test_to_undirected_lcc_on_disconnected_multidigraph() -> None:
    graph = nx.MultiDiGraph(crs="epsg:32630")
    for node in range(5):
        graph.add_node(node, x=float(node), y=0.0)
    graph.add_edge(0, 1, length=50.0, name="long")
    graph.add_edge(0, 1, length=30.0, name="short")
    graph.add_edge(1, 0, length=40.0, name="reverse")
    graph.add_edge(2, 1, length=10.0)  # reachable only if direction is ignored
    graph.add_edge(2, 2, length=5.0)
    graph.add_edge(3, 4, length=10.0)

    lcc, stats = to_undirected_lcc(graph)

    assert type(lcc) is nx.Graph
    assert set(lcc) == {0, 1, 2}
    assert lcc.edges[0, 1] == {"length": 30.0, "name": "short"}
    assert lcc.graph["crs"] == "epsg:32630"
    assert lcc.nodes[2] == {"x": 2.0, "y": 0.0}
    assert stats == {
        "n_nodes_input": 5,
        "n_nodes_lcc": 3,
        "pct_nodes_kept": pytest.approx(60.0),
        "n_components": 2,
        "n_edges_input": 6,
        "n_edges_lcc": 2,
        "n_self_loops_removed": 1,
    }
    assert graph.number_of_edges() == 6  # input untouched


def test_to_undirected_lcc_rejects_bad_input() -> None:
    with pytest.raises(ValueError, match="empty"):
        to_undirected_lcc(nx.MultiDiGraph())
    with pytest.raises(ValueError, match="length"):
        to_undirected_lcc(nx.path_graph(2))
