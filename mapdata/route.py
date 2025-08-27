# mapdata/route.py
from typing import Tuple, List, Optional
import os

import osmnx as ox
import networkx as nx

from mapdata.visualize import add_travel_time, shortest_path_by_time, visualize_path_on_graph

def compute_shortest_route_nodes(G: nx.Graph, origin_point: Tuple[float, float], dest_point: Tuple[float, float]) -> List[int]:
    if not any("travel_time" in d for _, _, d in G.edges(data=True)):
        G = add_travel_time(G)
    path_nodes = shortest_path_by_time(G, origin_point, dest_point)
    return path_nodes

def compute_and_save_route(G, origin_point, dest_point, output_html=None, open_in_browser=True):
    path_nodes = compute_shortest_route_nodes(G, origin_point, dest_point)
    if output_html is None:
        output_html = "mapdata/downloads/route_path.html"
    os.makedirs(os.path.dirname(output_html), exist_ok=True)
    return visualize_path_on_graph(G, path_nodes, output_html=output_html, open_in_browser=open_in_browser)
