"""
Streamlit Frontend — dropdown-based UI for the Boundary Map Visualization System.

Users select from cascading dropdowns:
  1. Country (required)
  2. State/Province (optional, filtered by selected country)
  3. District/City (optional, filtered by selected state)

No free-text input — selections are based on the pre-built hierarchy index.
"""

import sys
import os
import json
from pathlib import Path

# Add project root to sys.path so the `app` package is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
from app.main import process_request


# --- Paths ---
_INDEX_PATH = os.path.join(
    os.path.dirname(__file__), "..", "data", "admin_hierarchy_index.json"
)


@st.cache_data
def load_hierarchy_index() -> dict:
    """Load the pre-built admin hierarchy index (cached by Streamlit)."""
    with open(_INDEX_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# --- Page Configuration ---
st.set_page_config(
    page_title="Boundary Map Visualizer",
    page_icon="🗺️",
    layout="wide",
)

# --- Custom Styling ---
st.markdown(
    """
    <style>
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1a73e8;
        margin-bottom: 0.2rem;
    }
    .subtitle {
        font-size: 1.1rem;
        color: #666;
        margin-bottom: 1.5rem;
    }
    .result-box {
        background-color: #f0f7ff;
        border-left: 4px solid #1a73e8;
        padding: 12px 16px;
        border-radius: 4px;
        margin-bottom: 1rem;
    }
    .hierarchy-tag {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-right: 6px;
    }
    .tag-adm0 { background-color: #f0f0f0; color: #000; }
    .tag-adm1 { background-color: #dbeafe; color: #2563eb; }
    .tag-adm2 { background-color: #dcfce7; color: #16a34a; }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Header ---
st.markdown('<div class="main-title">🗺️ Boundary Map Visualizer</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="subtitle">Select a location to visualize its administrative boundaries</div>',
    unsafe_allow_html=True,
)

# --- Load hierarchy index ---
try:
    index = load_hierarchy_index()
except FileNotFoundError:
    st.error("❌ Hierarchy index not found. Run `python scripts/build_index.py` first.")
    st.stop()

# --- Extract data from index ---
country_list = [c["name"] for c in index.get("countries", [])]
country_to_sg = {c["name"]: c["shape_group"] for c in index.get("countries", [])}
states_by_country = index.get("states_by_country", {})
districts_by_state = index.get("districts_by_state", {})

# --- Sidebar Input Section ---
with st.sidebar:
    st.markdown("### 📍 Select Location")

    # Country dropdown
    selected_country = st.selectbox(
        "Country",
        options=[""] + country_list,
        index=0,
        placeholder="Select a country...",
    )

    # State dropdown (filtered by country)
    state_options = []
    if selected_country:
        sg = country_to_sg.get(selected_country, "")
        state_options = states_by_country.get(sg, [])

    selected_state = st.selectbox(
        "State / Province",
        options=[""] + state_options,
        index=0,
        placeholder="Select a state..." if state_options else "Select a country first",
        disabled=not bool(state_options),
    )

    # District dropdown (filtered by country + state)
    district_options = []
    if selected_country and selected_state:
        sg = country_to_sg.get(selected_country, "")
        key = f"{sg}|{selected_state}"
        district_options = districts_by_state.get(key, [])

    selected_district = st.selectbox(
        "District / City",
        options=[""] + district_options,
        index=0,
        placeholder="Select a district..." if district_options else "Select a state first",
        disabled=not bool(district_options),
    )

    st.markdown("")  # spacer
    generate_btn = st.button(
        "🌍 Generate Map",
        use_container_width=True,
        type="primary",
        disabled=not bool(selected_country),
    )

# --- Processing & Main Display ---
if selected_country:
    parts = [selected_country]
    if selected_state:
        parts.append(selected_state)
    if selected_district:
        parts.append(selected_district)
    location_desc = " → ".join(parts)
else:
    location_desc = ""

# Keep a placeholder for the map display area or processing status
if generate_btn and selected_country:
    with st.spinner(f"Generating map for {location_desc}..."):
        result = process_request(
            country=selected_country,
            admin1=selected_state if selected_state else "",
            admin2=selected_district if selected_district else "",
        )

    if result["errors"]:
        for error in result["errors"]:
            st.error(error)
    else:
        # Show hierarchy info
        hierarchy = result.get("hierarchy", {})
        tags_html = ""
        for level, name in hierarchy.items():
            css_class = f"tag-{level.lower()}"
            tags_html += f'<span class="hierarchy-tag {css_class}">{level}: {name}</span>'

        st.markdown(
            f'<div class="result-box">'
            f"<strong>Boundaries:</strong> {tags_html}"
            f"</div>",
            unsafe_allow_html=True,
        )

        # Display the map
        map_path = result["map_path"]
        if map_path and os.path.exists(map_path):
            with open(map_path, "r", encoding="utf-8") as f:
                map_html = f.read()
            st.components.v1.html(map_html, height=800, scrolling=True)
        else:
            st.warning("Map file was not generated.")
else:
    st.info("ℹ️ Use the sidebar on the left to select a location and generate the map.")
