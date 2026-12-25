"""Fetch (or load from cache) the pilot street networks and audit their topology."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import osmnx as ox
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))  # lets the script run without installing the package

from centralities.graph_checks import audit_graph  # noqa: E402
from centralities.osm_loader import load_city_graph, load_config  # noqa: E402


def main() -> None:
    """Audit every pilot city, print the table and save it as CSV."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--overpass-url",
        default=ox.settings.overpass_url,
        help="Overpass API to query, e.g. a mirror when the main server is saturated",
    )
    overpass_url = parser.parse_args().overpass_url
    if overpass_url != ox.settings.overpass_url:
        # Mirrors may lack a working /status page, on which OSMnx would wait 60 s per request.
        ox.settings.overpass_rate_limit = False
        ox.settings.overpass_url = overpass_url
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    cities, _seed = load_config(ROOT / "configs" / "cities_pilot.yaml")

    rows = []
    for city in cities:
        graph = load_city_graph(city, ROOT / "data" / "raw_cache")
        rows.append(audit_graph(graph, city.name, city.morphology_type))
    table = pd.DataFrame(rows)

    output = ROOT / "outputs" / "tables" / "pilot_audit.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(output, index=False)
    print(table.to_string(index=False, float_format="{:.3f}".format))
    print(f"\nSaved: {output.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
