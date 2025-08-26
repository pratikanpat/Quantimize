# mapdata/route.py
"""
Route helper utilities.

Provides:
- compute_shortest_route_nodes(G, origin_point, dest_point)
- compute_and_save_route(G, origin_point, dest_point, output_html=None, open_in_browser=True)

This module re-uses the robust routing/visualization helpers in mapdata.visualize.
"""

from typing import Tuple, List, Optional
import os

import osmnx as ox
import networkx as nx

# reuse implemented helpers from visualize (keeps logic in one place)
from mapdata.visualize import add_travel_time, shortest_path_by_time, visualize_path_on_graph


def _nearest_nodes(G, origin_point: Tuple[float, float], dest_point: Tuple[float, float]):
    """
    Return nearest node ids for origin_point and dest_point.
    origin_point and dest_point are (lat, lon).
    Uses osmnx nearest_nodes with fallbacks handled in shortest_path_by_time,
    but this helper is available if you need node ids separately.
    """
    try:
        orig = ox.nearest_nodes(G, origin_point[1], origin_point[0])
        dest = ox.nearest_nodes(G, dest_point[1], dest_point[0])
    except Exception:
        try:
            orig = ox.distance.nearest_nodes(G, origin_point[1], origin_point[0])
            dest = ox.distance.nearest_nodes(G, dest_point[1], dest_point[0])
        except Exception:
            # let caller handle fallback or exceptions
            raise
    return orig, dest


def compute_shortest_route_nodes(G: nx.Graph, origin_point: Tuple[float, float], dest_point: Tuple[float, float]) -> List[int]:
    """
    Compute the fastest (by 'travel_time') shortest path between origin and dest.
    Ensures 'travel_time' exists on G (calls add_travel_time if needed).
    Returns list of node ids in order.
    """
    # ensure travel_time attribute present
    if not any("travel_time" in d for _, _, d in G.edges(data=True)):
        G = add_travel_time(G)

    path_nodes = shortest_path_by_time(G, origin_point, dest_point)
    return path_nodes


def compute_and_save_route(
    G: nx.Graph,
    origin_point: Tuple[float, float],
    dest_point: Tuple[float, float],
    output_html: Optional[str] = None,
    open_in_browser: bool = True,
) -> Tuple[str, object]:
    """
    Compute the fastest route and save an interactive HTML (using visualize.visualize_path_on_graph).
    Returns (output_html_path, folium_map_object)
    """
    path_nodes = compute_shortest_route_nodes(G, origin_point, dest_point)

    if output_html is None:
        # create a reasonable default (uses catalog name not available here; caller can pass output)
        output_html = "mapdata/downloads/route_path.html"

    os.makedirs(os.path.dirname(output_html), exist_ok=True)
    return visualize_path_on_graph(G, path_nodes, output_html=output_html, open_in_browser=open_in_browser)
