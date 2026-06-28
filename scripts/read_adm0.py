"""
Script to read the geoBoundariesCGAZ_ADM0 dataset and print the first 5 rows.
"""

import json
import os

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "datasets", "geoBoundariesCGAZ_ADM0.geojson")

def main():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    features = data.get("features", [])
    print(f"Dataset: geoBoundariesCGAZ_ADM0.geojson")
    print(f"Total features: {len(features)}")
    print("-" * 60)

    for i, feature in enumerate(features[:5]):
        props = feature.get("properties", {})
        print(f"\nRow {i + 1}:")
        for key, value in props.items():
            print(f"  {key}: {value}")

    print("\n" + "-" * 60)
    print("Displayed first 5 rows.")

if __name__ == "__main__":
    main()
