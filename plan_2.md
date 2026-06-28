# Feature Specification: Hierarchical Administrative Boundary Support (ADM0 + ADM1 + ADM2)

## Objective

Extend the existing Agentic Geospatial Weather Visualization System to support **hierarchical administrative boundaries** using **Global ADM0, ADM1, and ADM2 GeoJSON datasets**.

The system should no longer treat administrative boundaries as independent datasets. Instead, it should model them as a geographic hierarchy.

The implementation should remain compatible with the existing LangGraph architecture and future weather visualization features.

---

# Background

The current implementation supports only a single administrative level.

This approach is sufficient for rendering simple country or state boundaries but becomes limiting when introducing:

- Zoom-based rendering
- District-level visualization
- Weather aggregation by administrative region
- Clickable administrative regions
- Future analytics

Instead, the system should retrieve the complete administrative hierarchy for a requested location.

Example:

```
Karachi

↓

Pakistan

↓

Sindh

↓

Karachi District
```

Rather than returning only one polygon, the Boundary Retrieval Tool should understand and expose the entire administrative hierarchy.

---

# Dataset Requirements

The project will use three global GeoJSON datasets.

```
ADM0
Countries

ADM1
States / Provinces

ADM2
Districts / Counties / Administrative Regions
```

Directory:

```text
data/

└── boundaries/

    ├── adm0.geojson

    ├── adm1.geojson

    └── adm2.geojson
```

These datasets should remain loaded independently.

No preprocessing into a single merged dataset is required for Version 1.

---

# LangGraph Workflow

The workflow remains deterministic.

```
START

↓

Geocoder Tool

↓

Boundary Retrieval Tool

↓

Map Specification Builder

↓

Renderer Tool

↓

END
```

The Boundary Retrieval Tool becomes significantly more capable while keeping the remaining workflow unchanged.

---

# Updated Tool Responsibilities

## 1. Geocoder Tool

Purpose

Resolve a user-provided location into structured geographic metadata.

Example Input

```json
{
  "location": "Karachi"
}
```

Example Output

```json
{
    "location": "Karachi",

    "country": "Pakistan",

    "admin1": "Sindh",

    "admin2": "Karachi",

    "latitude": 24.8607,

    "longitude": 67.0011,

    "bbox": [...]
}
```

Responsibilities

- Resolve location
- Determine parent administrative regions
- Return geographic metadata
- Never load GeoJSON datasets
- Never perform rendering

---

## 2. Boundary Retrieval Tool

This tool becomes the core GIS component.

Responsibilities

Load:

- ADM0 GeoJSON
- ADM1 GeoJSON
- ADM2 GeoJSON

Search each dataset independently.

Locate:

- Country polygon
- Province polygon
- District polygon

Construct a hierarchical representation.

Example Output

```json
{
    "hierarchy": {

        "ADM0": "Pakistan",

        "ADM1": "Sindh",

        "ADM2": "Karachi"

    },

    "boundaries": {

        "ADM0": {...},

        "ADM1": {...},

        "ADM2": {...}

    }
}
```

The tool should never perform rendering.

Its responsibility ends after retrieving the required geometries.

---

# Boundary Hierarchy

Instead of returning a single boundary, the tool should expose a complete hierarchy.

Example

```
Pakistan

└── Sindh

      └── Karachi
```

This hierarchy will later support:

- Weather aggregation
- Administrative drill-down
- Region analytics
- Zoom-based rendering
- Region selection

---

# Data Model

Every retrieved boundary should contain metadata.

Example

```json
{
    "name": "Karachi",

    "admin_level": "ADM2",

    "country": "Pakistan",

    "parent": "Sindh",

    "geometry": {...},

    "bbox": [...]
}
```

This metadata should remain available throughout the LangGraph workflow.

---

# Map Specification Builder

The MapSpec Builder should no longer assume only one boundary layer.

Instead, it should support multiple administrative layers.

Example

```json
{
  "viewport": {
    "auto_fit": true
  },

  "layers": [
    {
      "type": "boundary",

      "level": "ADM0",

      "name": "Pakistan",

      "visible": true,

      "style": {
        "color": "#000000",

        "weight": 3
      }
    },

    {
      "type": "boundary",

      "level": "ADM1",

      "name": "Sindh",

      "visible": true,

      "style": {
        "color": "#2563eb",

        "weight": 2
      }
    },

    {
      "type": "boundary",

      "level": "ADM2",

      "name": "Karachi",

      "visible": true,

      "style": {
        "color": "#16a34a",

        "weight": 1
      }
    }
  ]
}
```

The renderer should simply iterate over these layers.

---

# Renderer Tool

The Renderer Tool should remain completely generic.

Responsibilities

- Create Folium map
- Read MapSpec
- Render every layer
- Apply styles
- Attach tooltips
- Fit map bounds
- Save HTML

The renderer must never know:

- Which dataset produced the layer
- Whether the layer came from ADM0, ADM1, ADM2, or future weather tools
- How the layer was retrieved

Its only responsibility is rendering.

---

# Layer Ordering

Render boundaries from largest to smallest.

```
ADM0

↓

ADM1

↓

ADM2
```

This ensures smaller administrative regions remain visible.

---

# Tooltips

Every boundary should expose metadata.

Example tooltip

```
Name

Administrative Level

Parent Region

Country
```

Example

```
Karachi

ADM2

Sindh

Pakistan
```

This information should come directly from the Boundary Retrieval Tool.

---

# Future Compatibility

The architecture should be designed so that weather layers can later be added without modifying the renderer.

Future layers may include:

```
Boundary

↓

Temperature Raster

↓

Precipitation Raster

↓

Humidity Raster

↓

Wind Vector Layer

↓

Cloud Cover

↓

UV Index
```

Because the renderer consumes a generic MapSpec, these future layers should simply appear as additional entries inside the MapSpec.

No renderer redesign should be necessary.

---

# Future Zoom-Based Rendering

Although not implemented in Version 1, the architecture should support zoom-dependent visualization.

Example strategy

```
Zoom Level 0–5

↓

ADM0

--------------------------------

Zoom Level 6–8

↓

ADM0 + ADM1

--------------------------------

Zoom Level 9+

↓

ADM1 + ADM2
```

The current implementation should keep this extension in mind by storing administrative levels explicitly inside every boundary layer.

---

# Expected Outcome

After implementation, a request such as

```json
{
  "location": "Karachi"
}
```

should produce a LangGraph state containing:

- Geographic metadata
- Administrative hierarchy (ADM0 → ADM1 → ADM2)
- Boundary geometries for each level
- A generic MapSpec with multiple boundary layers
- A rendered interactive HTML map displaying the hierarchical administrative boundaries

This implementation establishes a scalable GIS foundation for the future integration of weather datasets, raster layers, vector fields, multi-layer visualization, and autonomous geospatial reasoning without requiring major architectural changes.
