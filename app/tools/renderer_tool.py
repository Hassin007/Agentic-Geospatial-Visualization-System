"""
Renderer Tool — transforms a MapSpec into an interactive Folium map.

The renderer knows nothing about locations, weather, or datasets.
Its only job is rendering layers from the map specification.
It supports multiple boundary layers with distinct styles and tooltips.
"""

import os

import folium

from app.graphs.state import BoundaryMapState


# Output directory for rendered maps
_ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "..", "artifacts", "maps")


def _ensure_output_dir():
    """Create the output directory if it doesn't exist."""
    os.makedirs(_ARTIFACTS_DIR, exist_ok=True)


def _compute_bounds(geojson: dict) -> list[list[float]] | None:
    """
    Compute bounding box from GeoJSON features.
    Returns [[south, west], [north, east]] for Folium's fit_bounds.
    """
    min_lat, min_lon = 90.0, 180.0
    max_lat, max_lon = -90.0, -180.0

    def _process_coords(coords):
        nonlocal min_lat, min_lon, max_lat, max_lon
        if isinstance(coords[0], (int, float)):
            # This is a single coordinate [lon, lat]
            lon, lat = coords[0], coords[1]
            min_lat = min(min_lat, lat)
            max_lat = max(max_lat, lat)
            min_lon = min(min_lon, lon)
            max_lon = max(max_lon, lon)
        else:
            for c in coords:
                _process_coords(c)

    for feature in geojson.get("features", []):
        geometry = feature.get("geometry", {})
        coords = geometry.get("coordinates", [])
        if coords:
            _process_coords(coords)

    if min_lat <= max_lat and min_lon <= max_lon:
        return [[min_lat, min_lon], [max_lat, max_lon]]
    return None


def renderer_node(state: BoundaryMapState) -> dict:
    """
    LangGraph node: render the map from the map specification.

    Reads: state["map_spec"]
    Updates: state["rendered_map_path"] or state["errors"]
    """
    map_spec = state.get("map_spec")

    if not map_spec:
        return {
            "errors": state.get("errors", [])
            + ["Renderer: No map specification available."]
        }

    try:
        _ensure_output_dir()

        # Create base map
        m = folium.Map(tiles="cartodbpositron")

        layers = map_spec.get("layers", [])
        viewport = map_spec.get("viewport", {})

        all_bounds = []
        last_bounds = None  # Track the most specific layer's bounds

        for layer in layers:
            layer_type = layer.get("type", "")

            if layer_type == "boundary":
                geojson_data = layer.get("geojson", {})
                style = layer.get("style", {})
                name = layer.get("name", "Boundary")
                level = layer.get("level", "")

                # Determine tooltip fields based on available properties
                # Use the injected _display_name, _admin_level, _parent, _country
                tooltip_fields = []
                tooltip_aliases = []

                # Check if the enriched properties exist
                sample_props = {}
                feats = geojson_data.get("features", [])
                if feats:
                    sample_props = feats[0].get("properties", {})

                if "_display_name" in sample_props:
                    tooltip_fields.append("_display_name")
                    tooltip_aliases.append("Name:")
                    tooltip_fields.append("_admin_level")
                    tooltip_aliases.append("Level:")
                    tooltip_fields.append("_parent")
                    tooltip_aliases.append("Parent:")
                    tooltip_fields.append("_country")
                    tooltip_aliases.append("Country:")
                elif "shapeName" in sample_props:
                    # Fallback for non-enriched data
                    tooltip_fields.append("shapeName")
                    tooltip_aliases.append("Region:")

                tooltip = None
                if tooltip_fields:
                    tooltip = folium.GeoJsonTooltip(
                        fields=tooltip_fields,
                        aliases=tooltip_aliases,
                        sticky=True,
                    )

                # Add GeoJSON layer with styling and tooltip
                layer_label = f"{name} ({level})" if level else name
                folium.GeoJson(
                    geojson_data,
                    name=layer_label,
                    style_function=lambda feature, s=style: {
                        "color": s.get("color", "#3388ff"),
                        "weight": s.get("weight", 2),
                        "fillColor": s.get("fillColor", "#3388ff"),
                        "fillOpacity": s.get("fillOpacity", 0.15),
                    },
                    tooltip=tooltip,
                ).add_to(m)

                # Compute bounds for this layer
                bounds = _compute_bounds(geojson_data)
                if bounds:
                    all_bounds.append(bounds)
                    last_bounds = bounds  # The last layer is the most specific

        # Fit viewport to the most specific layer (last one)
        # This ensures the map zooms into the smallest boundary selected
        if viewport.get("auto_fit", True) and last_bounds:
            m.fit_bounds(last_bounds)

        # Add layer control for toggling visibility
        folium.LayerControl().add_to(m)

        # Save the map
        output_path = os.path.join(_ARTIFACTS_DIR, "rendered_map.html")
        m.save(output_path)

        return {"rendered_map_path": os.path.abspath(output_path)}

    except Exception as e:
        return {
            "errors": state.get("errors", [])
            + [f"Renderer: Unexpected error — {str(e)}"]
        }
