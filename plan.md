# Agentic Weather Boundary Visualization System (LangGraph)

## Overview

Build an Agentic Geospatial Visualization System using LangGraph.

The initial version (V1) focuses ONLY on administrative boundary visualization. Weather layers, raster overlays, wind vectors, and multi-layer rendering will be added in future phases.

The system must follow an agentic architecture where all actions are performed through tools. The agent should not directly manipulate datasets or render maps.

The frontend will be built using Streamlit.

The backend will be built using LangGraph.

The rendering engine will be isolated behind a dedicated Rendering Tool.

---

# Project Structure

```text
app/

├── main.py

├── frontend/
│   ├── app.py
│   └── components/

├── tools/
│   ├── geocoder_tool.py
│   ├── boundary_retrieval_tool.py
│   ├── map_spec_builder_tool.py
│   └── renderer_tool.py

├── data/
│   ├── boundaries/
│   │   ├── adm0.geojson
│   │   └── adm1.geojson
│   │
│   └── weather/

├── graphs/
│   ├── state.py
│   └── workflow.py

├── artifacts/
│   └── maps/


```

---

# Initial Scope (V1)

Supported input:

```json
{
  "location": "Karachi"
}
```

Expected output:

Interactive map displaying the corresponding administrative boundary.

Example:

Karachi → Sindh boundary

Lahore → Punjab boundary

California → California boundary

France → France boundary

The system should generate an interactive HTML map and display it within Streamlit.

---

# LangGraph Architecture

The workflow should use a deterministic StateGraph instead of a ReAct agent.

Reason:

The sequence of operations is predictable and does not require open-ended reasoning loops.

Workflow:

```text
START

↓

Geocoder Tool

↓

Boundary Retrieval Tool

↓

Map Spec Builder Tool

↓

Renderer Tool

↓

END
```

---

# State Definition

Create a shared state object used by all nodes.

Example:

```python
class BoundaryMapState(TypedDict):

    request: dict

    location: str

    coordinates: dict | None

    boundary_data: dict | None

    map_spec: dict | None

    rendered_map_path: str | None

    errors: list[str]
```

Every tool should read from and update this state.

---

# Tool 1: Geocoder Tool

File:

```text
tools/geocoder_tool.py
```

Purpose:

Convert a location name into geographic metadata.

Input:

```json
{
  "location": "Karachi"
}
```

Responsibilities:

- Resolve location
- Determine country
- Determine state/province
- Determine bounding box if available

Output Example:

```json
{
  "location": "Karachi",
  "country": "Pakistan",
  "admin1": "Sindh",
  "bbox": [...]
}
```

Notes:

This tool does not load boundaries.

This tool only identifies the geographic target.

Future versions may use:

- OpenStreetMap
- Nominatim

For V1, a simple implementation is acceptable.

---

# Tool 2: Boundary Retrieval Tool

File:

```text
tools/boundary_retrieval_tool.py
```

Purpose:

Locate and retrieve the correct administrative boundary.

Input:

```json
{
  "country": "Pakistan",
  "admin1": "Sindh"
}
```

Responsibilities:

- Load global ADM0 and ADM1 GeoJSON datasets
- Search datasets
- Identify matching region
- Return boundary geometry

Example Output:

```json
{
  "boundary_name": "Sindh",
  "admin_level": "ADM1",
  "geojson": {...}
}
```

Important:

This tool is responsible for dataset interaction.

No rendering should occur here.

---

# Tool 3: Map Specification Builder Tool

File:

```text
tools/map_spec_builder_tool.py
```

Purpose:

Generate a renderer-independent map specification.

The renderer should never directly consume business logic.

Input:

```json
{
  "boundary_name": "Sindh",
  "geojson": {...}
}
```

Output:

```json
{
  "layers": [
    {
      "type": "boundary",
      "name": "Sindh",
      "geojson": {...},
      "style": {
        "color": "blue",
        "weight": 2
      }
    }
  ],

  "viewport": {
    "auto_fit": true
  }
}
```

Benefits:

Future weather layers can be added without modifying the renderer.

---

# Tool 4: Renderer Tool

File:

```text
tools/renderer_tool.py
```

Purpose:

Transform a MapSpec into an interactive map.

Input:

```json
{
  "layers": [...]
}
```

Responsibilities:

- Create map
- Add GeoJSON layer
- Attach tooltips
- Fit viewport
- Save map

Technology:

- Folium
- GeoPandas

Output:

```json
{
  "map_path": "artifacts/maps/rendered_map.html"
}
```

Important:

The renderer should know nothing about locations, weather, or datasets.

Its only job is rendering.

---

# LangGraph Workflow File

File:

```text
graphs/workflow.py
```

Responsibilities:

- Define StateGraph
- Register nodes
- Define edges
- Compile graph

Example Flow:

```python
graph.add_node("geocoder", geocoder_node)

graph.add_node(
    "boundary_retrieval",
    boundary_retrieval_node
)

graph.add_node(
    "map_spec_builder",
    map_spec_builder_node
)

graph.add_node(
    "renderer",
    renderer_node
)
```

Then:

```python
START
  →
geocoder
  →
boundary_retrieval
  →
map_spec_builder
  →
renderer
  →
END
```

---

# Backend Entry Point

File:

```text
main.py
```

Responsibilities:

- Receive request from frontend
- Initialize graph state
- Invoke compiled LangGraph
- Return final map path

Example:

```python
result = graph.invoke(
    {
        "request": {
            "location": "Karachi"
        }
    }
)
```

Return:

```python
result["rendered_map_path"]
```

---

# Frontend

File:

```text
frontend/app.py
```

Responsibilities:

- Collect location input
- Submit request
- Call backend
- Display generated map

Example UI:

```text
Location:
[ Karachi ]

[ Generate Map ]
```

Output:

Interactive map embedded in Streamlit.

Use:

```python
st.components.v1.html(...)
```

to render generated HTML.

---

# Future Phases (Not Part of V1)

Phase 2:

- Weather Retrieval Tool
- ERA5 Integration

Phase 3:

- Temperature Layer Rendering

Phase 4:

- Precipitation Layer Rendering

Phase 5:

- Wind Vector Rendering

Phase 6:

- Layer Manager

Phase 7:

- Multi-Layer Visualization

Phase 8:

- Region Selection and Analytics

The current implementation should be designed so these future tools can be added without changing existing tool interfaces.
