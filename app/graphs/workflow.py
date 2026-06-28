"""
LangGraph Workflow — defines the deterministic StateGraph for hierarchical
boundary map generation.

Pipeline: START → input_parser → boundary_retrieval → map_spec_builder → renderer → END
"""

from langgraph.graph import StateGraph, START, END

from app.graphs.state import BoundaryMapState
from app.tools.geocoder_tool import input_parser_node
from app.tools.boundary_retrieval_tool import boundary_retrieval_node
from app.tools.map_spec_builder_tool import map_spec_builder_node
from app.tools.renderer_tool import renderer_node


def build_graph() -> StateGraph:
    """Build and return the compiled boundary map workflow graph."""

    graph = StateGraph(BoundaryMapState)

    # Register nodes
    graph.add_node("input_parser", input_parser_node)
    graph.add_node("boundary_retrieval", boundary_retrieval_node)
    graph.add_node("map_spec_builder", map_spec_builder_node)
    graph.add_node("renderer", renderer_node)

    # Define linear edges
    graph.add_edge(START, "input_parser")
    graph.add_edge("input_parser", "boundary_retrieval")
    graph.add_edge("boundary_retrieval", "map_spec_builder")
    graph.add_edge("map_spec_builder", "renderer")
    graph.add_edge("renderer", END)

    return graph.compile()


# Pre-compiled graph instance for use by main.py and frontend
compiled_graph = build_graph()
