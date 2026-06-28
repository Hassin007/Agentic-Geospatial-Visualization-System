"""
Map Specification Builder Tool — generates a renderer-independent map spec.

Transforms hierarchical boundary data into a multi-layer specification
that the renderer can consume without knowing anything about locations,
datasets, or business logic.

Layers are ordered from largest to smallest (ADM0 → ADM1 → ADM2)
to ensure smaller administrative regions remain visible.
"""

from app.graphs.state import BoundaryMapState


# Distinct styles per administrative level (per feature spec)
_LAYER_STYLES = {
    "ADM0": {
        "color": "#000000",
        "weight": 3,
        "fillColor": "#000000",
        "fillOpacity": 0.05,
    },
    "ADM1": {
        "color": "#2563eb",
        "weight": 2,
        "fillColor": "#2563eb",
        "fillOpacity": 0.10,
    },
    "ADM2": {
        "color": "#16a34a",
        "weight": 1,
        "fillColor": "#16a34a",
        "fillOpacity": 0.15,
    },
}

# Layer ordering: largest to smallest
_LEVEL_ORDER = ["ADM0", "ADM1", "ADM2"]


def map_spec_builder_node(state: BoundaryMapState) -> dict:
    """
    LangGraph node: build a renderer-independent, multi-layer map specification.

    Reads: state["boundary_data"] (hierarchical format)
    Updates: state["map_spec"] or state["errors"]
    """
    boundary_data = state.get("boundary_data")

    if not boundary_data:
        return {
            "errors": state.get("errors", [])
            + ["Map Spec Builder: No boundary data available."]
        }

    hierarchy = boundary_data.get("hierarchy", {})
    boundaries = boundary_data.get("boundaries", {})

    if not boundaries:
        return {
            "errors": state.get("errors", [])
            + ["Map Spec Builder: Boundary data contains no boundaries."]
        }

    layers = []

    # Build layers in order: ADM0 → ADM1 → ADM2
    for level in _LEVEL_ORDER:
        if level not in boundaries:
            continue

        entry = boundaries[level]
        geojson = entry.get("geojson")
        if not geojson:
            continue

        # Inject tooltip metadata into GeoJSON feature properties
        # so the renderer can display Name, Level, Parent, Country
        for feature in geojson.get("features", []):
            props = feature.get("properties", {})
            props["_display_name"] = entry.get("name", "Unknown")
            props["_admin_level"] = level
            props["_parent"] = entry.get("parent", "—")
            props["_country"] = entry.get("country", "Unknown")

        layer = {
            "type": "boundary",
            "level": level,
            "name": entry.get("name", "Unknown"),
            "admin_level": level,
            "visible": True,
            "geojson": geojson,
            "style": _LAYER_STYLES.get(level, _LAYER_STYLES["ADM0"]).copy(),
        }

        layers.append(layer)

    if not layers:
        return {
            "errors": state.get("errors", [])
            + ["Map Spec Builder: No valid layers could be constructed."]
        }

    map_spec = {
        "layers": layers,
        "viewport": {
            "auto_fit": True,
        },
    }

    return {"map_spec": map_spec}
