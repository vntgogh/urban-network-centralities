"""Compute the four centralities of every cached pilot city and export the results.

Reads ``data/raw_cache/`` without ever writing to it or downloading anything.
With ``--max-nodes K``, information is evaluated on K nodes drawn with the
configured seed, and outputs get a ``_max<K>`` suffix so that a quick trial never
overwrites complete results.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import osmnx as ox
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))  # lets the script run without installing the package

from centralities.metrics import (  # noqa: E402
    compute_all_centralities,
    max_straightness_ratio,
    to_undirected_lcc,
)
from centralities.osm_loader import (  # noqa: E402
    CityConfig,
    cache_path,
    library_versions,
    load_config,
    slugify,
)

logger = logging.getLogger("compute_centralities")

MEASURES = ["betweenness", "closeness", "straightness", "information"]


def process_city(
    city: CityConfig, cache_dir: Path, output_dir: Path, max_nodes: int | None, seed: int
) -> list[dict[str, Any]]:
    """Compute and save one city; return its summary rows, one per measure."""
    source = cache_path(city, cache_dir)
    start = time.perf_counter()
    lcc, lcc_stats = to_undirected_lcc(ox.load_graphml(source))
    table = compute_all_centralities(lcc, max_nodes=max_nodes, seed=seed)
    max_ratio = max_straightness_ratio(lcc)
    duration = time.perf_counter() - start

    n_information = int(table["information"].notna().sum())
    truncated = n_information < len(table)
    suffix = f"_max{max_nodes}" if max_nodes is not None else ""
    slug = slugify(city.name)

    # x and y are UTM metres, kept so that maps can be drawn from this file alone.
    table.insert(0, "x", pd.Series(dict(lcc.nodes(data="x"))))
    table.insert(1, "y", pd.Series(dict(lcc.nodes(data="y"))))
    table.to_csv(output_dir / f"{slug}_centralities{suffix}.csv")

    metadata = {
        "city": city.name,
        "morphology_type": city.morphology_type,
        "source_graph": source.name,
        "crs": str(lcc.graph["crs"]),
        "status": "truncated" if truncated else "complete",
        "max_nodes": max_nodes,
        "seed": seed,
        "n_nodes_information": n_information,
        **lcc_stats,
        "max_straightness_node": float(table["straightness"].max()),
        "max_straightness_pair_ratio": max_ratio,
        "duration_s": round(duration, 2),
        **library_versions(),
    }
    (output_dir / f"{slug}_meta{suffix}.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    return [
        {
            "city": city.name,
            "morphology_type": city.morphology_type,
            "measure": measure,
            "mean": table[measure].mean(),
            "median": table[measure].median(),
            "std": table[measure].std(ddof=0),  # the nodes are the whole population
            "min": table[measure].min(),
            "max": table[measure].max(),
            "n_nodes": int(table[measure].count()),
            "pct_nodes_lcc": lcc_stats["pct_nodes_kept"],
            "status": "truncated" if table[measure].isna().any() else "complete",
        }
        for measure in MEASURES
    ]


def _positive_int(text: str) -> int:
    """Parse a command-line integer that must be at least 1."""
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def main() -> None:
    """Process all cities in parallel, then save and print the summary table."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--max-nodes",
        type=_positive_int,
        help="evaluate information on this many randomly drawn nodes only (quick trial)",
    )
    max_nodes = parser.parse_args().max_nodes

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    versions = library_versions()
    logger.info(
        "osmnx %s, networkx %s", versions["osmnx_version"], versions["networkx_version"]
    )

    cities, seed = load_config(ROOT / "configs" / "cities_pilot.yaml")
    cache_dir = ROOT / "data" / "raw_cache"
    missing = [city.name for city in cities if not cache_path(city, cache_dir).exists()]
    if missing:
        parser.exit(
            1, f"Not in the cache: {', '.join(missing)}. Run scripts/01_fetch_pilot.py first.\n"
        )

    output_dir = ROOT / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)
    workers = max(1, min(len(cities), (os.cpu_count() or 1) // 2))
    logger.info("Computing %d cities with %d processes", len(cities), workers)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [
            pool.submit(process_city, city, cache_dir, output_dir, max_nodes, seed)
            for city in cities
        ]
        rows = []
        for city, future in zip(cities, futures, strict=True):
            city_rows = future.result()
            logger.info(
                "%s: done, %.1f %% of nodes kept", city.name, city_rows[0]["pct_nodes_lcc"]
            )
            rows.extend(city_rows)

    summary = pd.DataFrame(rows)
    suffix = f"_max{max_nodes}" if max_nodes is not None else ""
    output = ROOT / "outputs" / "tables" / f"centralities_summary{suffix}.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(output, index=False)
    print(summary.to_string(index=False, float_format="{:.4g}".format))
    print(f"\nSaved: {output.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
