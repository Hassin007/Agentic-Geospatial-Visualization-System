"""
Boundary Retrieval Tool — locates and retrieves hierarchical administrative boundaries.

Searches the global ADM0, ADM1, and ADM2 GeoJSON datasets to find matching
boundaries and constructs a hierarchical representation.

This tool is responsible for all dataset interaction.
No rendering occurs here.
"""

import json
import os

from app.graphs.state import BoundaryMapState

# Paths to the GeoJSON datasets (relative to this file's location)
_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
_ADM0_PATH = os.path.join(_DATA_DIR, "geoBoundariesCGAZ_ADM0.geojson")
_ADM1_PATH = os.path.join(_DATA_DIR, "geoBoundariesCGAZ_ADM1.geojson")
_ADM2_PATH = os.path.join(_DATA_DIR, "geoBoundariesCGAZ_ADM2.geojson")

# Cache loaded datasets in memory to avoid re-reading on every request
_cache: dict[str, dict] = {}


def _load_geojson(path: str) -> dict:
    """Load and cache a GeoJSON file."""
    if path not in _cache:
        with open(path, "r", encoding="utf-8") as f:
            _cache[path] = json.load(f)
    return _cache[path]


def _safe_str(props: dict, key: str) -> str:
    """Safely get a string property, returning '' if None or missing."""
    val = props.get(key)
    return val if val is not None else ""


def _search_feature(geojson_data: dict, match_fn) -> dict | None:
    """Search for a single feature in a GeoJSON FeatureCollection."""
    for feature in geojson_data.get("features", []):
        props = feature.get("properties", {})
        if match_fn(props):
            return feature
    return None


def _make_feature_collection(feature: dict) -> dict:
    """Wrap a single feature in a FeatureCollection."""
    return {
        "type": "FeatureCollection",
        "features": [feature],
    }


def boundary_retrieval_node(state: BoundaryMapState) -> dict:
    """
    LangGraph node: retrieve hierarchical administrative boundaries.

    Reads: state["coordinates"] (country_code, admin1, admin2)
    Updates: state["boundary_data"] or state["errors"]

    Returns a hierarchical structure:
    {
        "hierarchy": {"ADM0": "Pakistan", "ADM1": "Sindh", "ADM2": "Karachi"},
        "boundaries": {
            "ADM0": {"name": ..., "admin_level": ..., "country": ..., "parent": None, "geojson": ...},
            "ADM1": {"name": ..., "admin_level": ..., "country": ..., "parent": "Pakistan", "geojson": ...},
            "ADM2": {"name": ..., "admin_level": ..., "country": ..., "parent": "Sindh", "geojson": ...},
        }
    }
    """
    coordinates = state.get("coordinates")

    if not coordinates:
        return {
            "errors": state.get("errors", [])
            + ["Boundary Retrieval: No coordinates available."]
        }

    country = coordinates.get("country", "")
    shape_group = coordinates.get("country_code", "")  # alpha-3 code
    admin1 = coordinates.get("admin1", "")
    admin2 = coordinates.get("admin2", "")

    hierarchy = {}
    boundaries = {}

    try:
        # --- Always retrieve ADM0 (country) ---
        adm0_data = _load_geojson(_ADM0_PATH)
        adm0_feature = _search_feature(
            adm0_data,
            lambda props: _safe_str(props, "shapeGroup").upper() == shape_group.upper(),
        )

        if adm0_feature is None:
            # Try by country name
            adm0_feature = _search_feature(
                adm0_data,
                lambda props: _safe_str(props, "shapeName").lower() == country.lower(),
            )

        if adm0_feature is None:
            return {
                "errors": state.get("errors", [])
                + [f"Boundary Retrieval: Country '{country}' not found."]
            }

        country_name = adm0_feature["properties"]["shapeName"]
        hierarchy["ADM0"] = country_name
        boundaries["ADM0"] = {
            "name": country_name,
            "admin_level": "ADM0",
            "country": country_name,
            "parent": None,
            "geojson": _make_feature_collection(adm0_feature),
        }

        # --- Retrieve ADM1 (state/province) if requested ---
        if admin1:
            adm1_data = _load_geojson(_ADM1_PATH)

            # Exact match
            adm1_feature = _search_feature(
                adm1_data,
                lambda props: (
                    _safe_str(props, "shapeName").lower() == admin1.lower()
                    and _safe_str(props, "shapeGroup").upper() == shape_group.upper()
                ),
            )

            # Contains match fallback
            if adm1_feature is None:
                adm1_feature = _search_feature(
                    adm1_data,
                    lambda props: (
                        admin1.lower() in _safe_str(props, "shapeName").lower()
                        and _safe_str(props, "shapeGroup").upper() == shape_group.upper()
                    ),
                )

            if adm1_feature is not None:
                state_name = adm1_feature["properties"]["shapeName"]
                hierarchy["ADM1"] = state_name
                boundaries["ADM1"] = {
                    "name": state_name,
                    "admin_level": "ADM1",
                    "country": country_name,
                    "parent": country_name,
                    "geojson": _make_feature_collection(adm1_feature),
                }

                # --- Retrieve ADM2 (district) if requested ---
                if admin2:
                    adm2_data = _load_geojson(_ADM2_PATH)

                    # Exact match within the same country
                    adm2_feature = _search_feature(
                        adm2_data,
                        lambda props: (
                            _safe_str(props, "shapeName").lower() == admin2.lower()
                            and _safe_str(props, "shapeGroup").upper() == shape_group.upper()
                        ),
                    )

                    # Contains match fallback
                    if adm2_feature is None:
                        adm2_feature = _search_feature(
                            adm2_data,
                            lambda props: (
                                admin2.lower() in _safe_str(props, "shapeName").lower()
                                and _safe_str(props, "shapeGroup").upper() == shape_group.upper()
                            ),
                        )

                    if adm2_feature is not None:
                        dist_name = adm2_feature["properties"]["shapeName"]
                        hierarchy["ADM2"] = dist_name
                        boundaries["ADM2"] = {
                            "name": dist_name,
                            "admin_level": "ADM2",
                            "country": country_name,
                            "parent": state_name,
                            "geojson": _make_feature_collection(adm2_feature),
                        }
                    else:
                        return {
                            "errors": state.get("errors", [])
                            + [f"Boundary Retrieval: District '{admin2}' not found in '{country}'."]
                        }
            else:
                return {
                    "errors": state.get("errors", [])
                    + [f"Boundary Retrieval: State '{admin1}' not found in '{country}'."]
                }

        return {
            "boundary_data": {
                "hierarchy": hierarchy,
                "boundaries": boundaries,
            }
        }

    except FileNotFoundError as e:
        return {
            "errors": state.get("errors", [])
            + [f"Boundary Retrieval: Dataset file not found — {str(e)}"]
        }
    except Exception as e:
        return {
            "errors": state.get("errors", [])
            + [f"Boundary Retrieval: Unexpected error — {str(e)}"]
        }
