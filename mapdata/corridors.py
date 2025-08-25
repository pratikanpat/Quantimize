# # mapdata/corridors.py
# import json
# import os
# from typing import List, Tuple, Dict

# import networkx as nx
# import osmnx as ox

# # helper reused defaults (can be tuned)
# DEFAULT_SPEEDS = {
#     "motorway": 80, "trunk": 70, "primary": 60, "secondary": 50,
#     "tertiary": 40, "residential": 30, "service": 20, None: 30
# }

# def add_travel_time(G: nx.Graph, default_speeds: dict = None) -> nx.Graph:
#     """Add travel_time attribute (seconds) to each edge. Idempotent-ish."""
#     if default_speeds is None:
#         default_speeds = DEFAULT_SPEEDS

#     if G.is_multigraph():
#         edges_iter = G.edges(keys=True, data=True)
#         for u, v, k, data in edges_iter:
#             length = data.get("length")
#             if length is None:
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
#             data["travel_time"] = length / speed_mps
#     else:
#         for u, v, data in G.edges(data=True):
#             length = data.get("length")
#             if length is None:
#                 data["travel_time"] = float("inf")
#                 continue
#             # same speed detection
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
#             data["travel_time"] = length / speed_mps

#     return G

# def k_shortest_paths_by_time(G: nx.Graph, source: int, target: int, k: int=5) -> List[List[int]]:
#     """
#     Use networkx.shortest_simple_paths (Yen-like) with 'travel_time' weight.
#     Returns up to k paths (each path is a list of node ids).
#     """
#     # ensure travel_time is present
#     if not any("travel_time" in d for _, _, d in G.edges(data=True)):
#         G = add_travel_time(G)

#     # generator yields paths ordered by total weight
#     gen = nx.shortest_simple_paths(G, source, target, weight="travel_time")
#     paths = []
#     try:
#         for _ in range(k):
#             p = next(gen)
#             paths.append(p)
#     except StopIteration:
#         pass
#     return paths

# def path_stats(G: nx.Graph, path: List[int]) -> Dict:
#     """
#     Compute summary stats for a path:
#       - total_length_m
#       - total_travel_time_s
#       - num_nodes
#       - num_edges
#       - avg_speed_kph (estimated)
#       - intersections (count of nodes with degree>2 on path)
#     """
#     total_length = 0.0
#     total_time = 0.0
#     num_edges = 0
#     intersections = 0

#     for i in range(len(path) - 1):
#         u = path[i]
#         v = path[i+1]
#         # pick best edge data among parallel edges: choose min travel_time
#         edges = G.get_edge_data(u, v)
#         if edges is None:
#             continue
#         # edges is dict keyed by key if multigraph, or a single dict
#         best = None
#         if isinstance(edges, dict):
#             # pick the edge with min travel_time
#             best = min(edges.values(), key=lambda d: d.get("travel_time", float("inf")))
#         else:
#             best = edges
#         length = best.get("length", 0.0)
#         t = best.get("travel_time", 0.0)
#         total_length += length
#         total_time += t
#         num_edges += 1

#     for n in path:
#         if G.degree(n) > 2:
#             intersections += 1

#     avg_speed_kph = (total_length / total_time * 3.6) if total_time > 0 else 0.0

#     return {
#         "total_length_m": total_length,
#         "total_travel_time_s": total_time,
#         "num_nodes": len(path),
#         "num_edges": num_edges,
#         "avg_speed_kph": avg_speed_kph,
#         "intersections": intersections
#     }

# def generate_k_corridors(G: nx.Graph, origin_point: Tuple[float,float], dest_point: Tuple[float,float], k: int=5):
#     """
#     High-level: find nearest nodes to origin/dest, generate k paths and return list of dicts {path, stats}.
#     origin_point/dest_point are (lat, lon). We use osmnx.nearest_nodes to get source & target.
#     """
#     try:
#         source = ox.nearest_nodes(G, origin_point[1], origin_point[0])
#         target = ox.nearest_nodes(G, dest_point[1], dest_point[0])
#     except Exception:
#         source = ox.distance.nearest_nodes(G, origin_point[1], origin_point[0])
#         target = ox.distance.nearest_nodes(G, dest_point[1], dest_point[0])

#     paths = k_shortest_paths_by_time(G, source, target, k=k)
#     corridors = []
#     for p in paths:
#         stats = path_stats(G, p)
#         corridors.append({"nodes": p, "stats": stats})
#     return corridors

# def sort_and_score_corridors(corridors: List[Dict], scoring_weights: Dict = None):
#     """
#     Score corridors using a weighted sum of normalized features.
#     Default weights (you can tune): travel_time 0.6, length 0.2, intersections 0.2
#     Returns corridors sorted ascending by score (lower better).
#     Each corridor dict gets corridor['score'] added.
#     """
#     if scoring_weights is None:
#         scoring_weights = {"travel_time": 0.6, "length": 0.2, "intersections": 0.2}

#     # collect raw values
#     times = [c["stats"]["total_travel_time_s"] for c in corridors]
#     lengths = [c["stats"]["total_length_m"] for c in corridors]
#     inters = [c["stats"]["intersections"] for c in corridors]

#     def normalize(lst):
#         mn = min(lst) if lst else 0
#         mx = max(lst) if lst else 1
#         if mx == mn:
#             return [1.0 for _ in lst]
#         return [(v - mn) / (mx - mn) for v in lst]

#     norm_t = normalize(times)
#     norm_l = normalize(lengths)
#     norm_i = normalize(inters)

#     for i, c in enumerate(corridors):
#         score = (scoring_weights["travel_time"] * norm_t[i] +
#                  scoring_weights["length"] * norm_l[i] +
#                  scoring_weights["intersections"] * norm_i[i])
#         c["score"] = float(score)

#     corridors_sorted = sorted(corridors, key=lambda x: x["score"])
#     return corridors_sorted

# # utility to save corridor summary to disk for inspection
# def save_corridors_summary(corridors: List[Dict], output_path: str):
#     os.makedirs(os.path.dirname(output_path), exist_ok=True)
#     with open(output_path, "w", encoding="utf-8") as f:
#         json.dump(corridors, f, indent=2)
#     return output_path



































# mapdata/corridors.py
"""
Corridor generation utilities.

Key functions:
- add_travel_time(G, default_speeds=None)
- generate_k_corridors(G, origin_point, dest_point, k=5)
- sort_and_score_corridors(corridors, scoring_weights=None)
- save_corridors_summary(corridors, output_path)
"""

import json
import os
from typing import List, Tuple, Dict

import networkx as nx
import osmnx as ox

# default speeds (kph) for missing speed/maxspeed data
DEFAULT_SPEEDS = {
    "motorway": 80, "trunk": 70, "primary": 60, "secondary": 50,
    "tertiary": 40, "residential": 30, "service": 20, None: 30
}


def add_travel_time(G: nx.Graph, default_speeds: dict = None) -> nx.Graph:
    """Add travel_time attribute (seconds) to each edge. Idempotent-ish."""
    if default_speeds is None:
        default_speeds = DEFAULT_SPEEDS

    if G.is_multigraph():
        edges_iter = G.edges(keys=True, data=True)
        for u, v, k, data in edges_iter:
            length = data.get("length")
            if length is None:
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
            data["travel_time"] = length / speed_mps
    else:
        for u, v, data in G.edges(data=True):
            length = data.get("length")
            if length is None:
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
            data["travel_time"] = length / speed_mps

    return G


# ------------------- helper: collapse multigraph -> simple DiGraph -------------------

def to_weighted_digraph_from_multigraph(G: nx.Graph, weight_attr: str = "travel_time") -> nx.DiGraph:
    """
    Convert a MultiGraph/MultiDiGraph to a simple DiGraph where each (u,v) edge
    has attribute 'weight' equal to the minimum weight_attr among parallel edges.
    This DiGraph is suitable for algorithms that don't support MultiGraphs.
    """
    H = nx.DiGraph()
    H.add_nodes_from(G.nodes(data=True))

    # iterate over all edges in the multigraph and keep best (min) weight per (u,v)
    for u, v, data in G.edges(data=True):
        # If multigraph with keys, networkx will still iterate duplicates; this handles both cases
        w = data.get(weight_attr)
        if w is None:
            # if weight not present, skip adding (or set to inf)
            continue
        if H.has_edge(u, v):
            # keep minimum weight
            if w < H[u][v]["weight"]:
                H[u][v]["weight"] = w
        else:
            H.add_edge(u, v, weight=w)
    return H


# ------------------- k-shortest (Yen-like via networkx.shortest_simple_paths) -------------------

def k_shortest_paths_by_time(G: nx.Graph, source: int, target: int, k: int = 5) -> List[List[int]]:
    """
    Return up to k shortest simple paths by 'travel_time' between source and target.
    Converts multigraph -> simple DiGraph using min travel_time among parallel edges.
    """
    # ensure travel_time exists
    if not any("travel_time" in d for _, _, d in G.edges(data=True)):
        G = add_travel_time(G)

    # Convert to DiGraph with weight attribute 'weight'
    H = to_weighted_digraph_from_multigraph(G, weight_attr="travel_time")

    if source not in H or target not in H:
        # fallback: try nearest nodes resolution outside this function if caller made an error
        raise ValueError("Source or target node not present in simplified graph.")

    gen = nx.shortest_simple_paths(H, source, target, weight="weight")
    paths = []
    try:
        for _ in range(k):
            p = next(gen)
            paths.append(p)
    except StopIteration:
        pass
    return paths


# ------------------- path statistics & scoring -------------------

def path_stats(G: nx.Graph, path: List[int]) -> Dict:
    """
    Compute summary stats for a path using the original multigraph G:
      - total_length_m
      - total_travel_time_s
      - num_nodes
      - num_edges
      - avg_speed_kph (estimated)
      - intersections (count of nodes with degree>2 on path)
    """
    total_length = 0.0
    total_time = 0.0
    num_edges = 0
    intersections = 0

    for i in range(len(path) - 1):
        u = path[i]
        v = path[i + 1]
        # get all parallel edges between u and v (if multigraph)
        edges = G.get_edge_data(u, v)
        if edges is None:
            # try reversed in case of direction mismatch
            edges = G.get_edge_data(v, u)
            if edges is None:
                continue

        # edges is dict (for multigraph) or a single dict for simple graph
        best = None
        if isinstance(edges, dict):
            # pick the edge with min travel_time (safest representative)
            best = min(edges.values(), key=lambda d: d.get("travel_time", float("inf")))
        else:
            best = edges

        length = best.get("length", 0.0)
        t = best.get("travel_time", 0.0)
        total_length += length
        total_time += t
        num_edges += 1

    for n in path:
        if G.degree(n) > 2:
            intersections += 1

    avg_speed_kph = (total_length / total_time * 3.6) if total_time > 0 else 0.0

    return {
        "total_length_m": total_length,
        "total_travel_time_s": total_time,
        "num_nodes": len(path),
        "num_edges": num_edges,
        "avg_speed_kph": avg_speed_kph,
        "intersections": intersections,
    }


def generate_k_corridors(G: nx.Graph, origin_point: Tuple[float, float], dest_point: Tuple[float, float], k: int = 5):
    """
    High-level: find nearest nodes to origin/dest, generate k paths and return list of dicts {nodes, stats}.
    origin_point/dest_point are (lat, lon). We use osmnx.nearest_nodes to get source & target.
    """
    try:
        source = ox.nearest_nodes(G, origin_point[1], origin_point[0])
        target = ox.nearest_nodes(G, dest_point[1], dest_point[0])
    except Exception:
        # fallback to alternate API
        try:
            source = ox.distance.nearest_nodes(G, origin_point[1], origin_point[0])
            target = ox.distance.nearest_nodes(G, dest_point[1], dest_point[0])
        except Exception:
            # last resort, attempt simple linear search (not ideal)
            # raise a helpful error instead
            raise RuntimeError("Failed to determine nearest nodes for origin/destination.")

    paths = k_shortest_paths_by_time(G, source, target, k=k)
    corridors = []
    for p in paths:
        stats = path_stats(G, p)
        corridors.append({"nodes": p, "stats": stats})
    return corridors


def sort_and_score_corridors(corridors: List[Dict], scoring_weights: Dict = None):
    """
    Score corridors using a weighted sum of normalized features.
    Default weights (you can tune): travel_time 0.6, length 0.2, intersections 0.2
    Returns corridors sorted ascending by score (lower better).
    Each corridor dict gets corridor['score'] added.
    """
    if scoring_weights is None:
        scoring_weights = {"travel_time": 0.6, "length": 0.2, "intersections": 0.2}

    times = [c["stats"]["total_travel_time_s"] for c in corridors]
    lengths = [c["stats"]["total_length_m"] for c in corridors]
    inters = [c["stats"]["intersections"] for c in corridors]

    def normalize(lst):
        mn = min(lst) if lst else 0
        mx = max(lst) if lst else 1
        if mx == mn:
            return [1.0 for _ in lst]
        return [(v - mn) / (mx - mn) for v in lst]

    norm_t = normalize(times)
    norm_l = normalize(lengths)
    norm_i = normalize(inters)

    for i, c in enumerate(corridors):
        score = (scoring_weights["travel_time"] * norm_t[i] +
                 scoring_weights["length"] * norm_l[i] +
                 scoring_weights["intersections"] * norm_i[i])
        c["score"] = float(score)

    corridors_sorted = sorted(corridors, key=lambda x: x["score"])
    return corridors_sorted


def save_corridors_summary(corridors: List[Dict], output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(corridors, f, indent=2)
    return output_path
