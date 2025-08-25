# # mapdata/visualize.py
# import os
# import webbrowser
# from typing import Optional, Tuple, List

# import folium
# import osmnx as ox
# import networkx as nx
# from shapely.geometry import LineString
# import json

# CATT_PATH = "mapdata/catalog.json"


# def _safe_filename(name: str) -> str:
#     # remove chars that often cause issues in filenames
#     return name.replace("/", "_").replace(",", "").replace(" ", "_")


# def load_graph_from_catalog(place_name: str, network_type: str):
#     """Load a graphml filepath stored in catalog.json for place_name."""
#     if not os.path.exists(CATT_PATH):
#         raise FileNotFoundError(f"Catalog not found at {CATT_PATH}")
#     with open(CATT_PATH, "r") as f:
#         catalog = json.load(f)
#     if place_name not in catalog:
#         raise FileNotFoundError(f"{place_name} not found in catalog.")
#     entry = catalog[place_name]
#     if entry.get("network_type") != network_type:
#         raise ValueError("Network type mismatch.")
#     filepath = entry.get("mapfile")
#     if not filepath or not os.path.exists(filepath):
#         raise FileNotFoundError(f"GraphML file not found at {filepath}")
#     G = ox.load_graphml(filepath)
#     return G


# def center_of_graph(G) -> Tuple[float, float]:
#     """Return (lat, lon) center of the graph's bounding box."""
#     nodes_gdf, edges_gdf = ox.graph_to_gdfs(G, nodes=True, edges=True)
#     bounds = nodes_gdf.total_bounds  # [minx, miny, maxx, maxy]
#     center_x = (bounds[0] + bounds[2]) / 2.0
#     center_y = (bounds[1] + bounds[3]) / 2.0
#     # osmnx uses x=lon, y=lat
#     return (center_y, center_x)


# def _linestring_to_coords(ls: LineString):
#     coords = []
#     for x, y in ls.coords:
#         coords.append((y, x))
#     return coords


# def visualize_graph(
#     place_name: str,
#     network_type: str,
#     output_html: Optional[str] = None,
#     open_in_browser: bool = True,
#     sample_edges: Optional[int] = None,
# ):
#     """
#     Create an interactive HTML with folium showing the map graph.
#     If sample_edges is provided (int), only first N edges are drawn (helps performance).
#     """
#     G = load_graph_from_catalog(place_name, network_type)
#     center = center_of_graph(G)
#     m = folium.Map(location=center, zoom_start=13, control_scale=True)

#     nodes_gdf, edges_gdf = ox.graph_to_gdfs(G, nodes=True, edges=True)

#     if sample_edges and isinstance(sample_edges, int) and sample_edges > 0:
#         edges_iter = edges_gdf.iloc[:sample_edges].itertuples()
#     else:
#         edges_iter = edges_gdf.itertuples()

#     for e in edges_iter:
#         geom = e.geometry
#         if geom is None:
#             continue
#         if hasattr(geom, "geoms"):
#             for part in geom.geoms:
#                 coords = _linestring_to_coords(part)
#                 folium.PolyLine(coords, weight=1, opacity=0.6).add_to(m)
#         else:
#             coords = _linestring_to_coords(geom)
#             folium.PolyLine(coords, weight=1, opacity=0.6).add_to(m)

#     folium.CircleMarker(location=center, radius=3, fill=True, tooltip=place_name).add_to(m)

#     if not output_html:
#         safe_name = _safe_filename(f"{place_name}_{network_type}_map")
#         output_html = f"mapdata/downloads/{safe_name}.html"
#     os.makedirs(os.path.dirname(output_html), exist_ok=True)
#     m.save(output_html)
#     print(f"Saved interactive map to {output_html}")
#     if open_in_browser:
#         webbrowser.open("file://" + os.path.abspath(output_html))
#     return output_html, G, m



# def visualize_path_on_graph(
#     G,
#     path_nodes: List[int],
#     output_html: str = "mapdata/downloads/path_map.html",
#     open_in_browser: bool = True,
#     background_sample: int = 2000,
# ):
#     """
#     Given a graph G and a list of node IDs path_nodes (in order), produce an HTML highlighting the path.
#     background_sample: number of edges to draw faintly as the map background for context.
#     This implementation robustly handles multiple osmnx versions when calling graph_to_gdfs().
#     """
#     center = center_of_graph(G)
#     m = folium.Map(location=center, zoom_start=13, control_scale=True)

#     # --- robustly get edges_gdf from osmnx.graph_to_gdfs ---
#     try:
#         res = ox.graph_to_gdfs(G, nodes=False, edges=True)
#         # res may be a GeoDataFrame, or a tuple/list containing one or more items.
#         if isinstance(res, (tuple, list)):
#             # try to find the GeoDataFrame-like object (has 'geometry' attribute)
#             edges_gdf = None
#             for item in res:
#                 if hasattr(item, "geometry"):
#                     edges_gdf = item
#                     break
#             if edges_gdf is None:
#                 # fallback: assume last item is edges
#                 edges_gdf = res[-1]
#         else:
#             edges_gdf = res
#     except Exception:
#         # fallback: call full nodes+edges and take the edges (works for all versions)
#         try:
#             nodes_gdf, edges_gdf = ox.graph_to_gdfs(G, nodes=True, edges=True)
#         except Exception as e:
#             # as a last resort, raise a helpful error
#             raise RuntimeError("Failed to extract edges GeoDataFrame from graph with osmnx.") from e

#     # draw a sampled background of edges lightly
#     sample = min(len(edges_gdf), background_sample) if edges_gdf is not None else 0
#     if sample > 0:
#         for e in edges_gdf.iloc[:sample].itertuples():
#             geom = e.geometry
#             if geom is None:
#                 continue
#             if hasattr(geom, "geoms"):
#                 for part in geom.geoms:
#                     folium.PolyLine(_linestring_to_coords(part), weight=1, opacity=0.15).add_to(m)
#             else:
#                 folium.PolyLine(_linestring_to_coords(geom), weight=1, opacity=0.15).add_to(m)

#     # build path coordinates from nodes
#     path_coords = []
#     for n in path_nodes:
#         node_data = G.nodes[n]
#         lat = node_data.get("y") or node_data.get("lat") or node_data.get("latitude")
#         lon = node_data.get("x") or node_data.get("lon") or node_data.get("longitude")
#         if lat is None or lon is None:
#             continue
#         path_coords.append((lat, lon))

#     # draw path
#     if path_coords:
#         folium.PolyLine(path_coords, weight=6, opacity=0.9).add_to(m)
#         folium.Marker(location=path_coords[0], popup="start").add_to(m)
#         folium.Marker(location=path_coords[-1], popup="end").add_to(m)

#     os.makedirs(os.path.dirname(output_html), exist_ok=True)
#     m.save(output_html)
#     print(f"Saved path map to {output_html}")
#     if open_in_browser:
#         webbrowser.open("file://" + os.path.abspath(output_html))
#     return output_html, m


# # ------------------- routing utilities -------------------


# def add_travel_time(G, default_speeds=None):
#     """
#     Ensure each edge has a 'travel_time' attribute in seconds.
#     default_speeds: dict mapping highway type -> speed_kph
#     """
#     if default_speeds is None:
#         default_speeds = {
#             "motorway": 80,
#             "trunk": 70,
#             "primary": 60,
#             "secondary": 50,
#             "tertiary": 40,
#             "residential": 30,
#             "service": 20,
#             None: 30,
#         }

#     # iterate over multi-edges with keys where available
#     if G.is_multigraph():
#         edge_iter = G.edges(keys=True, data=True)
#         for u, v, k, data in edge_iter:
#             length_m = data.get("length")
#             if length_m is None:
#                 data["travel_time"] = float("inf")
#                 continue

#             speed_kph = None
#             if "speed_kph" in data:
#                 try:
#                     speed_kph = float(data["speed_kph"])
#                 except Exception:
#                     speed_kph = None
#             elif "maxspeed" in data:
#                 try:
#                     speed_kph = float(str(data["maxspeed"]).split()[0])
#                 except Exception:
#                     speed_kph = None

#             if speed_kph is None:
#                 hw = data.get("highway")
#                 if isinstance(hw, list):
#                     hw = hw[0]
#                 speed_kph = default_speeds.get(hw, default_speeds.get(None))

#             speed_mps = max(0.1, float(speed_kph) * 1000.0 / 3600.0)
#             data["travel_time"] = length_m / speed_mps
#     else:
#         for u, v, data in G.edges(data=True):
#             length_m = data.get("length")
#             if length_m is None:
#                 data["travel_time"] = float("inf")
#                 continue

#             speed_kph = None
#             if "speed_kph" in data:
#                 try:
#                     speed_kph = float(data["speed_kph"])
#                 except Exception:
#                     speed_kph = None
#             elif "maxspeed" in data:
#                 try:
#                     speed_kph = float(str(data["maxspeed"]).split()[0])
#                 except Exception:
#                     speed_kph = None

#             if speed_kph is None:
#                 hw = data.get("highway")
#                 if isinstance(hw, list):
#                     hw = hw[0]
#                 speed_kph = default_speeds.get(hw, default_speeds.get(None))

#             speed_mps = max(0.1, float(speed_kph) * 1000.0 / 3600.0)
#             data["travel_time"] = length_m / speed_mps

#     return G


# def shortest_path_by_time(G, origin_point: Tuple[float, float], dest_point: Tuple[float, float]) -> List[int]:
#     """
#     origin_point, dest_point are (lat, lon).
#     Returns list of node ids representing the shortest path by travel_time.
#     """
#     # find nearest nodes (handle osmnx API changes)
#     try:
#         orig = ox.nearest_nodes(G, origin_point[1], origin_point[0])
#         dest = ox.nearest_nodes(G, dest_point[1], dest_point[0])
#     except Exception:
#         orig = ox.distance.nearest_nodes(G, origin_point[1], origin_point[0])
#         dest = ox.distance.nearest_nodes(G, dest_point[1], dest_point[0])

#     # if no travel_time attribute exists, add it
#     if not any("travel_time" in d for _, _, d in G.edges(data=True)):
#         G = add_travel_time(G)

#     path = nx.shortest_path(G, orig, dest, weight="travel_time")
#     return path


# def compute_and_visualize_shortest_path(
#     place_name: str,
#     network_type: str,
#     start_lat: float,
#     start_lon: float,
#     end_lat: float,
#     end_lon: float,
#     output_html: Optional[str] = None,
#     open_in_browser: bool = True,
# ):
#     """
#     Find nearest nodes to start/end coords, compute shortest path by 'travel_time', and visualize it.
#     """
#     G = load_graph_from_catalog(place_name, network_type)
#     origin = (start_lat, start_lon)
#     dest = (end_lat, end_lon)

#     path_nodes = shortest_path_by_time(G, origin, dest)

#     if not output_html:
#         safe_name = _safe_filename(f"{place_name}_{network_type}_path")
#         output_html = f"mapdata/downloads/{safe_name}.html"

#     return visualize_path_on_graph(G, path_nodes, output_html=output_html, open_in_browser=open_in_browser)






























































# mapdata/visualize.py
"""
Visualize graphs and paths using folium + osmnx.

Provides:
- load_graph_from_catalog(place_name, network_type)
- visualize_graph(...)
- visualize_path_on_graph(...)
- add_travel_time(G, default_speeds=None)
- shortest_path_by_time(G, origin_point, dest_point)
- compute_and_visualize_shortest_path(...)
"""

import os
import json
import math
import webbrowser
from typing import Optional, Tuple, List

import folium
import osmnx as ox
import networkx as nx
from shapely.geometry import LineString

CATT_PATH = "mapdata/catalog.json"


# ------------------- helpers -------------------

def _safe_filename(name: str) -> str:
    return name.replace("/", "_").replace(",", "").replace(" ", "_")


def _haversine_meters(lat1, lon1, lat2, lon2) -> float:
    """Great-circle distance in meters between two lat/lon points."""
    R = 6371000.0  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _nearest_node_fallback(G, x_lon, y_lat):
    """
    Naive nearest node search (x=lon, y=lat). Returns node id with smallest haversine distance.
    Works if scikit-learn is not installed. Slower for large graphs.
    """
    best_node = None
    best_dist = float("inf")
    for n, data in G.nodes(data=True):
        node_lat = data.get("y") or data.get("lat") or data.get("latitude")
        node_lon = data.get("x") or data.get("lon") or data.get("longitude")
        if node_lat is None or node_lon is None:
            continue
        d = _haversine_meters(y_lat, x_lon, node_lat, node_lon)
        if d < best_dist:
            best_dist = d
            best_node = n
    return best_node


def _linestring_to_coords(ls: LineString):
    coords = []
    for x, y in ls.coords:
        coords.append((y, x))
    return coords


# ------------------- catalog / graph loader -------------------

def load_graph_from_catalog(place_name: str, network_type: str):
    """Load a graph from the catalog.json entry for place_name/network_type."""
    if not os.path.exists(CATT_PATH):
        raise FileNotFoundError(f"Catalog not found at {CATT_PATH}")
    with open(CATT_PATH, "r", encoding="utf-8") as f:
        catalog = json.load(f)
    if place_name not in catalog:
        raise FileNotFoundError(f"{place_name} not found in catalog.")
    entry = catalog[place_name]
    if entry.get("network_type") != network_type:
        raise ValueError("Network type mismatch.")
    filepath = entry.get("mapfile")
    if not filepath or not os.path.exists(filepath):
        raise FileNotFoundError(f"GraphML file not found at {filepath}")
    G = ox.load_graphml(filepath)
    return G


# ------------------- visualization (graph) -------------------

def center_of_graph(G) -> Tuple[float, float]:
    """Return (lat, lon) center of the graph's bounding box."""
    nodes_gdf, edges_gdf = ox.graph_to_gdfs(G, nodes=True, edges=True)
    bounds = nodes_gdf.total_bounds  # [minx, miny, maxx, maxy]
    center_x = (bounds[0] + bounds[2]) / 2.0
    center_y = (bounds[1] + bounds[3]) / 2.0
    return (center_y, center_x)


def visualize_graph(
    place_name: str,
    network_type: str,
    output_html: Optional[str] = None,
    open_in_browser: bool = True,
    sample_edges: Optional[int] = None,
):
    """
    Create an interactive HTML with folium showing the map graph.
    If sample_edges is provided (int), only first N edges are drawn (helps performance).
    """
    G = load_graph_from_catalog(place_name, network_type)
    center = center_of_graph(G)
    m = folium.Map(location=center, zoom_start=13, control_scale=True)

    # get nodes/edges GeoDataFrames (compatible with multiple osmnx versions)
    try:
        res = ox.graph_to_gdfs(G, nodes=True, edges=True)
        # if res is tuple/list, try to pick nodes and edges
        if isinstance(res, (tuple, list)) and len(res) >= 2:
            nodes_gdf = res[0]
            edges_gdf = res[1]
        else:
            # some versions return a pair directly
            nodes_gdf, edges_gdf = res
    except Exception:
        # try again with nodes=True, edges=True explicitly (fallback)
        nodes_gdf, edges_gdf = ox.graph_to_gdfs(G, nodes=True, edges=True)

    if sample_edges and isinstance(sample_edges, int) and sample_edges > 0:
        edges_iter = edges_gdf.iloc[:sample_edges].itertuples()
    else:
        edges_iter = edges_gdf.itertuples()

    for e in edges_iter:
        geom = e.geometry
        if geom is None:
            continue
        if hasattr(geom, "geoms"):
            for part in geom.geoms:
                coords = _linestring_to_coords(part)
                folium.PolyLine(coords, weight=1, opacity=0.6).add_to(m)
        else:
            coords = _linestring_to_coords(geom)
            folium.PolyLine(coords, weight=1, opacity=0.6).add_to(m)

    folium.CircleMarker(location=center, radius=3, fill=True, tooltip=place_name).add_to(m)

    if not output_html:
        safe_name = _safe_filename(f"{place_name}_{network_type}_map")
        output_html = f"mapdata/downloads/{safe_name}.html"
    os.makedirs(os.path.dirname(output_html), exist_ok=True)
    m.save(output_html)
    print(f"Saved interactive map to {output_html}")
    if open_in_browser:
        webbrowser.open("file://" + os.path.abspath(output_html))
    return output_html, G, m


# ------------------- visualization (path) -------------------

def visualize_path_on_graph(
    G,
    path_nodes: List[int],
    output_html: str = "mapdata/downloads/path_map.html",
    open_in_browser: bool = True,
    background_sample: int = 2000,
):
    """
    Given a graph G and a list of node IDs path_nodes (in order), produce an HTML highlighting the path.
    background_sample: number of edges to draw faintly as the map background for context.
    This implementation robustly handles multiple osmnx versions when calling graph_to_gdfs().
    """
    center = center_of_graph(G)
    m = folium.Map(location=center, zoom_start=13, control_scale=True)

    # --- robustly get edges_gdf from osmnx.graph_to_gdfs ---
    try:
        res = ox.graph_to_gdfs(G, nodes=False, edges=True)
        if isinstance(res, (tuple, list)):
            edges_gdf = None
            for item in res:
                if hasattr(item, "geometry"):
                    edges_gdf = item
                    break
            if edges_gdf is None:
                edges_gdf = res[-1]
        else:
            edges_gdf = res
    except Exception:
        # fallback: call full nodes+edges and take the edges
        try:
            nodes_gdf, edges_gdf = ox.graph_to_gdfs(G, nodes=True, edges=True)
        except Exception as e:
            raise RuntimeError("Failed to extract edges GeoDataFrame from graph with osmnx.") from e

    # draw a sampled background of edges lightly
    sample = min(len(edges_gdf), background_sample) if edges_gdf is not None else 0
    if sample > 0:
        for e in edges_gdf.iloc[:sample].itertuples():
            geom = e.geometry
            if geom is None:
                continue
            if hasattr(geom, "geoms"):
                for part in geom.geoms:
                    folium.PolyLine(_linestring_to_coords(part), weight=1, opacity=0.15).add_to(m)
            else:
                folium.PolyLine(_linestring_to_coords(geom), weight=1, opacity=0.15).add_to(m)

    # build path coordinates from nodes
    path_coords = []
    for n in path_nodes:
        node_data = G.nodes[n]
        lat = node_data.get("y") or node_data.get("lat") or node_data.get("latitude")
        lon = node_data.get("x") or node_data.get("lon") or node_data.get("longitude")
        if lat is None or lon is None:
            continue
        path_coords.append((lat, lon))

    # draw path
    if path_coords:
        folium.PolyLine(path_coords, weight=6, opacity=0.9).add_to(m)
        folium.Marker(location=path_coords[0], popup="start").add_to(m)
        folium.Marker(location=path_coords[-1], popup="end").add_to(m)

    os.makedirs(os.path.dirname(output_html), exist_ok=True)
    m.save(output_html)
    print(f"Saved path map to {output_html}")
    if open_in_browser:
        webbrowser.open("file://" + os.path.abspath(output_html))
    return output_html, m


# ------------------- routing utilities -------------------

def add_travel_time(G, default_speeds=None):
    """
    Ensure each edge has a 'travel_time' attribute in seconds.
    default_speeds: dict mapping highway type -> speed_kph
    """
    if default_speeds is None:
        default_speeds = {
            "motorway": 80,
            "trunk": 70,
            "primary": 60,
            "secondary": 50,
            "tertiary": 40,
            "residential": 30,
            "service": 20,
            None: 30,
        }

    # iterate over multi-edges with keys where available
    if G.is_multigraph():
        edge_iter = G.edges(keys=True, data=True)
        for u, v, k, data in edge_iter:
            length_m = data.get("length")
            if length_m is None:
                data["travel_time"] = float("inf")
                continue

            speed_kph = None
            if "speed_kph" in data:
                try:
                    speed_kph = float(data["speed_kph"])
                except Exception:
                    speed_kph = None
            elif "maxspeed" in data:
                try:
                    # 'maxspeed' might be "50 mph" or "50" or a list
                    speed_kph = float(str(data["maxspeed"]).split()[0])
                except Exception:
                    speed_kph = None

            if speed_kph is None:
                hw = data.get("highway")
                if isinstance(hw, list):
                    hw = hw[0]
                speed_kph = default_speeds.get(hw, default_speeds.get(None))

            speed_mps = max(0.1, float(speed_kph) * 1000.0 / 3600.0)
            data["travel_time"] = length_m / speed_mps
    else:
        for u, v, data in G.edges(data=True):
            length_m = data.get("length")
            if length_m is None:
                data["travel_time"] = float("inf")
                continue

            speed_kph = None
            if "speed_kph" in data:
                try:
                    speed_kph = float(data["speed_kph"])
                except Exception:
                    speed_kph = None
            elif "maxspeed" in data:
                try:
                    speed_kph = float(str(data["maxspeed"]).split()[0])
                except Exception:
                    speed_kph = None

            if speed_kph is None:
                hw = data.get("highway")
                if isinstance(hw, list):
                    hw = hw[0]
                speed_kph = default_speeds.get(hw, default_speeds.get(None))

            speed_mps = max(0.1, float(speed_kph) * 1000.0 / 3600.0)
            data["travel_time"] = length_m / speed_mps

    return G


def shortest_path_by_time(G, origin_point: Tuple[float, float], dest_point: Tuple[float, float]) -> List[int]:
    """
    origin_point, dest_point are (lat, lon).
    Returns list of node ids representing the shortest path by travel_time.
    """
    # find nearest nodes (handle osmnx API and missing scikit-learn)
    try:
        orig = ox.nearest_nodes(G, origin_point[1], origin_point[0])
        dest = ox.nearest_nodes(G, dest_point[1], dest_point[0])
    except ImportError:
        # sklearn missing -> fallback
        orig = _nearest_node_fallback(G, origin_point[1], origin_point[0])
        dest = _nearest_node_fallback(G, dest_point[1], dest_point[0])
    except Exception:
        # any other error -> best-effort fallback
        try:
            orig = ox.distance.nearest_nodes(G, origin_point[1], origin_point[0])
            dest = ox.distance.nearest_nodes(G, dest_point[1], dest_point[0])
        except Exception:
            orig = _nearest_node_fallback(G, origin_point[1], origin_point[0])
            dest = _nearest_node_fallback(G, dest_point[1], dest_point[0])

    # if no travel_time attribute exists, add it
    if not any("travel_time" in d for _, _, d in G.edges(data=True)):
        G = add_travel_time(G)

    path = nx.shortest_path(G, orig, dest, weight="travel_time")
    return path


def compute_and_visualize_shortest_path(
    place_name: str,
    network_type: str,
    start_lat: float,
    start_lon: float,
    end_lat: float,
    end_lon: float,
    output_html: Optional[str] = None,
    open_in_browser: bool = True,
):
    """
    Find nearest nodes to start/end coords, compute shortest path by 'travel_time', and visualize it.
    """
    G = load_graph_from_catalog(place_name, network_type)
    origin = (start_lat, start_lon)
    dest = (end_lat, end_lon)

    path_nodes = shortest_path_by_time(G, origin, dest)

    if not output_html:
        safe_name = _safe_filename(f"{place_name}_{network_type}_path")
        output_html = f"mapdata/downloads/{safe_name}.html"

    return visualize_path_on_graph(G, path_nodes, output_html=output_html, open_in_browser=open_in_browser)
