"""
Shared state definition for the Boundary Map workflow.

Every node in the LangGraph pipeline reads from and updates this state.
"""

from typing import TypedDict


class BoundaryMapState(TypedDict):
    """State object shared across all workflow nodes."""

    # Original user request, e.g. {"country": "Pakistan", "admin1": "Sindh", "admin2": "Karachi"}
    request: dict

    # Extracted location name (kept for backward compatibility)
    location: str

    # Parsed input: country, country_code (shape_group), admin1, admin2
    coordinates: dict | None

    # Hierarchical boundary data:
    # {
    #   "hierarchy": {"ADM0": "Pakistan", "ADM1": "Sindh", "ADM2": "Karachi"},
    #   "boundaries": {
    #     "ADM0": {"name": ..., "admin_level": ..., "country": ..., "parent": ..., "geojson": ...},
    #     "ADM1": {...},
    #     "ADM2": {...}
    #   }
    # }
    boundary_data: dict | None

    # Renderer-independent map specification (multi-layer)
    map_spec: dict | None

    # Path to the generated HTML map file
    rendered_map_path: str | None

    # Error accumulator — tools append messages here on failure
    errors: list[str]
