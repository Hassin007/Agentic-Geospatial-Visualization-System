"""
Backend entry point — receives structured location requests, runs the
LangGraph pipeline, and returns the path to the rendered map.
"""

from app.graphs.workflow import compiled_graph


def process_request(country: str, admin1: str = "", admin2: str = "") -> dict:
    """
    Process a structured location request through the boundary map pipeline.

    Args:
        country: Country name (e.g. "Pakistan")
        admin1: State/province name (optional, e.g. "Sindh")
        admin2: District/city name (optional, e.g. "Karachi")

    Returns:
        dict with keys:
            - "map_path": absolute path to the rendered HTML map (or None)
            - "errors": list of error messages (empty if successful)
            - "hierarchy": dict of admin levels → names
    """
    initial_state = {
        "request": {
            "country": country,
            "admin1": admin1,
            "admin2": admin2,
        },
        "location": country,
        "coordinates": None,
        "boundary_data": None,
        "map_spec": None,
        "rendered_map_path": None,
        "errors": [],
    }

    result = compiled_graph.invoke(initial_state)

    boundary_data = result.get("boundary_data") or {}
    hierarchy = boundary_data.get("hierarchy", {})

    return {
        "map_path": result.get("rendered_map_path"),
        "errors": result.get("errors", []),
        "hierarchy": hierarchy,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Boundary Map Generator")
    parser.add_argument("--country", required=True, help="Country name")
    parser.add_argument("--admin1", default="", help="State/Province name")
    parser.add_argument("--admin2", default="", help="District/City name")
    args = parser.parse_args()

    print(f"Processing: country={args.country}, admin1={args.admin1}, admin2={args.admin2}")
    output = process_request(args.country, args.admin1, args.admin2)

    if output["errors"]:
        print(f"Errors: {output['errors']}")
    else:
        hierarchy = output["hierarchy"]
        levels = " -> ".join(f"{k}: {v}" for k, v in hierarchy.items())
        print(f"Hierarchy: {levels}")
        print(f"Map saved to: {output['map_path']}")
