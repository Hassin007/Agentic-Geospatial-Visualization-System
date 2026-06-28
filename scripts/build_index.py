"""
Build Admin Hierarchy Index — one-time script to generate a lightweight
JSON index mapping countries → states → districts.

Uses spatial containment (Shapely point-in-polygon) to associate ADM2
districts with their parent ADM1 states, since the ADM2 GeoJSON has no
parent reference in its properties.

Usage:
    python scripts/build_index.py

Output:
    app/data/admin_hierarchy_index.json
"""

import json
import os
import sys
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shapely.geometry import shape

# Paths
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "app", "data")
ADM0_PATH = os.path.join(DATA_DIR, "geoBoundariesCGAZ_ADM0.geojson")
ADM1_PATH = os.path.join(DATA_DIR, "geoBoundariesCGAZ_ADM1.geojson")
ADM2_PATH = os.path.join(DATA_DIR, "geoBoundariesCGAZ_ADM2.geojson")
OUTPUT_PATH = os.path.join(DATA_DIR, "admin_hierarchy_index.json")


def load_geojson(path: str, label: str) -> dict:
    """Load a GeoJSON file with progress info."""
    print(f"  Loading {label}...", end=" ", flush=True)
    start = time.time()
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    elapsed = time.time() - start
    n = len(data.get("features", []))
    print(f"{n} features ({elapsed:.1f}s)")
    return data


def build_index():
    """Build the admin hierarchy index."""
    print("=" * 60)
    print("Building Admin Hierarchy Index")
    print("=" * 60)

    # --- Load datasets ---
    print("\n1. Loading datasets...")
    adm0_data = load_geojson(ADM0_PATH, "ADM0 (countries)")
    adm1_data = load_geojson(ADM1_PATH, "ADM1 (states)")
    adm2_data = load_geojson(ADM2_PATH, "ADM2 (districts)")

    # --- Extract countries ---
    print("\n2. Extracting countries...")
    countries = []
    shape_group_to_country = {}
    for feat in adm0_data["features"]:
        props = feat["properties"]
        name = props.get("shapeName", "")
        sg = props.get("shapeGroup", "")
        if name and sg:
            countries.append({"name": name, "shape_group": sg})
            shape_group_to_country[sg] = name

    countries.sort(key=lambda c: c["name"])
    print(f"  Found {len(countries)} countries")

    # --- Group ADM1 states by country ---
    print("\n3. Grouping states by country...")
    states_by_country = {}
    adm1_shapes = {}  # shapeGroup -> {shapeName: shapely_geometry}

    for feat in adm1_data["features"]:
        props = feat["properties"]
        sg = props.get("shapeGroup", "")
        name = props.get("shapeName", "")
        if sg and name:
            if sg not in states_by_country:
                states_by_country[sg] = []
            states_by_country[sg].append(name)

            # Build shapely geometries for spatial containment
            if sg not in adm1_shapes:
                adm1_shapes[sg] = {}
            try:
                adm1_shapes[sg][name] = shape(feat["geometry"])
            except Exception:
                pass

    # Sort state lists
    for sg in states_by_country:
        states_by_country[sg] = sorted(set(states_by_country[sg]))

    total_states = sum(len(v) for v in states_by_country.values())
    print(f"  Found {total_states} states across {len(states_by_country)} countries")

    # --- Map ADM2 districts to parent ADM1 states ---
    print("\n4. Mapping districts to parent states (spatial containment)...")
    districts_by_state = {}
    total_adm2 = len(adm2_data["features"])
    matched = 0
    unmatched = 0

    for i, feat in enumerate(adm2_data["features"]):
        if (i + 1) % 500 == 0 or i == 0:
            print(f"  Processing district {i + 1}/{total_adm2}...", flush=True)

        props = feat["properties"]
        sg = props.get("shapeGroup", "")
        dist_name = props.get("shapeName", "")

        if not sg or not dist_name:
            unmatched += 1
            continue

        # Get ADM1 shapes for this country
        country_adm1 = adm1_shapes.get(sg, {})
        if not country_adm1:
            # No ADM1 data for this country — skip
            unmatched += 1
            continue

        # Find parent state using representative point
        try:
            dist_geom = shape(feat["geometry"])
            rep_point = dist_geom.representative_point()

            parent_state = None
            for state_name, state_geom in country_adm1.items():
                if state_geom.contains(rep_point):
                    parent_state = state_name
                    break

            if parent_state:
                key = f"{sg}|{parent_state}"
                if key not in districts_by_state:
                    districts_by_state[key] = []
                districts_by_state[key].append(dist_name)
                matched += 1
            else:
                unmatched += 1
        except Exception:
            unmatched += 1

    # Sort district lists
    for key in districts_by_state:
        districts_by_state[key] = sorted(set(districts_by_state[key]))

    total_districts = sum(len(v) for v in districts_by_state.values())
    print(f"  Matched: {matched}, Unmatched: {unmatched}")
    print(f"  Total district entries: {total_districts}")

    # --- Write index ---
    print("\n5. Writing index...")
    index = {
        "countries": countries,
        "states_by_country": states_by_country,
        "districts_by_state": districts_by_state,
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)

    file_size = os.path.getsize(OUTPUT_PATH)
    print(f"  Saved to: {OUTPUT_PATH}")
    print(f"  File size: {file_size / 1024:.1f} KB")

    print("\n" + "=" * 60)
    print("Index build complete!")
    print("=" * 60)


if __name__ == "__main__":
    build_index()
