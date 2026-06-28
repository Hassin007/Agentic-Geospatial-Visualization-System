"""
Input Parser Tool — extracts structured location data from the user request.

With the dropdown-based frontend, users select from available countries,
states, and districts. This node parses that structured input and prepares
it for the Boundary Retrieval Tool.

Replaces the former Geocoder Tool (Nominatim is no longer needed since
users select from dropdowns rather than typing free text).
"""

import json
import os

from app.graphs.state import BoundaryMapState


# Path to the pre-built hierarchy index
_INDEX_PATH = os.path.join(
    os.path.dirname(__file__), "..", "data", "admin_hierarchy_index.json"
)

# Cached index
_index_cache: dict | None = None


def _load_index() -> dict:
    """Load and cache the admin hierarchy index."""
    global _index_cache
    if _index_cache is None:
        with open(_INDEX_PATH, "r", encoding="utf-8") as f:
            _index_cache = json.load(f)
    return _index_cache


def input_parser_node(state: BoundaryMapState) -> dict:
    """
    LangGraph node: parse structured location input from the request.

    Reads: state["request"] (country, admin1, admin2 from dropdowns)
    Updates: state["coordinates"] or state["errors"]
    """
    request = state.get("request", {})
    country_name = request.get("country", "")

    if not country_name:
        return {
            "errors": state.get("errors", [])
            + ["Input Parser: No country selected."]
        }

    try:
        index = _load_index()

        # Resolve country name → shape_group (alpha-3 code)
        shape_group = None
        for c in index.get("countries", []):
            if c["name"] == country_name:
                shape_group = c["shape_group"]
                break

        if not shape_group:
            return {
                "errors": state.get("errors", [])
                + [f"Input Parser: Country '{country_name}' not found in index."]
            }

        admin1 = request.get("admin1", "")
        admin2 = request.get("admin2", "")

        coordinates = {
            "country": country_name,
            "country_code": shape_group,  # alpha-3 (e.g. PAK)
            "admin1": admin1 if admin1 else "",
            "admin2": admin2 if admin2 else "",
        }

        return {
            "coordinates": coordinates,
            "location": country_name,  # for backward compatibility
        }

    except FileNotFoundError:
        return {
            "errors": state.get("errors", [])
            + ["Input Parser: Hierarchy index not found. Run scripts/build_index.py first."]
        }
    except Exception as e:
        return {
            "errors": state.get("errors", [])
            + [f"Input Parser: Unexpected error — {str(e)}"]
        }
