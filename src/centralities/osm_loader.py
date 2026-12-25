"""Extraction, metric projection and local caching of OSMnx street networks."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import time
import unicodedata
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import networkx as nx
import osmnx as ox
import yaml

logger = logging.getLogger(__name__)

RETRY_DELAYS_S = (5, 10, 20, 40)


@dataclass(frozen=True)
class CityConfig:
    """One urban extract and all the parameters that determine its graph."""

    name: str
    morphology_type: str
    lat: float
    lon: float
    dist_m: float
    network_type: str = "drive"
    dist_type: str = "bbox"
    simplify: bool = True
    retain_all: bool = True


def load_config(path: Path) -> tuple[list[CityConfig], int]:
    """Read the YAML sample file; return the city configurations and the seed."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    cities = [
        CityConfig(
            name=city["name"],
            morphology_type=city["morphology_type"],
            lat=float(city["center"][0]),
            lon=float(city["center"][1]),
            **raw["extraction"],
        )
        for city in raw["cities"]
    ]
    return cities, int(raw["seed"])


def library_versions() -> dict[str, str]:
    """Return the exact versions of the graph libraries in use."""
    return {"osmnx_version": ox.__version__, "networkx_version": nx.__version__}


def slugify(name: str) -> str:
    """Turn a city name into a lowercase ASCII slug."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


def _extraction_params(city: CityConfig) -> dict[str, Any]:
    """Return the parameters that affect the graph (labels are excluded)."""
    params = asdict(city)
    del params["name"], params["morphology_type"]
    return params


def cache_path(city: CityConfig, cache_dir: Path) -> Path:
    """Return ``<cache_dir>/<slug>_<hash>.graphml`` for this extract."""
    payload = json.dumps(_extraction_params(city), sort_keys=True)
    digest = hashlib.sha256(payload.encode()).hexdigest()[:10]
    return cache_dir / f"{slugify(city.name)}_{digest}.graphml"


def _download(city: CityConfig) -> nx.MultiDiGraph:
    """Download an extract, retrying with growing delays on unusable responses.

    OSMnx itself retries on HTTP 429/502/504, but not when a server reports an
    internal error with status 200.
    """
    for delay in (*RETRY_DELAYS_S, None):
        try:
            return ox.graph_from_point(
                (city.lat, city.lon),
                city.dist_m,
                dist_type=city.dist_type,
                network_type=city.network_type,
                simplify=city.simplify,
                retain_all=city.retain_all,
            )
        except ox._errors.InsufficientResponseError:
            if delay is None:
                raise
            logger.warning("%s: unusable response, retrying in %s s", city.name, delay)
            time.sleep(delay)
    raise AssertionError("unreachable")


def load_city_graph(city: CityConfig, cache_dir: Path) -> nx.MultiDiGraph:
    """Load a projected graph from the cache, downloading it only if absent.

    Node ``x``/``y`` are UTM metres. Edge ``length`` is the length in metres
    computed by OSMnx before projection; projecting leaves it unchanged.
    A JSON file next to the ``.graphml`` records how it was extracted.
    """
    versions = library_versions()
    logger.info(
        "osmnx %s, networkx %s", versions["osmnx_version"], versions["networkx_version"]
    )
    path = cache_path(city, cache_dir)
    if path.exists():
        logger.info("%s: cache hit (%s)", city.name, path.name)
        return ox.load_graphml(path)

    logger.info(
        "%s: downloading from %s (OSMnx waits and retries silently if the server is busy)",
        city.name,
        ox.settings.overpass_url,
    )
    ox.settings.use_cache = False  # the .graphml is the cache; avoid a stray ./cache folder
    graph = ox.project_graph(_download(city))

    cache_dir.mkdir(parents=True, exist_ok=True)
    metadata = {
        "city": city.name,
        "params": _extraction_params(city),
        "overpass_url": ox.settings.overpass_url,
        "crs": str(graph.graph["crs"]),
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **versions,
    }
    path.with_suffix(".json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    # Write then rename, so an interrupted run never leaves a truncated cache file.
    partial = path.with_suffix(".partial")
    ox.save_graphml(graph, partial)
    partial.replace(path)
    return graph
