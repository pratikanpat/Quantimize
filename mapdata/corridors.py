# # mapdata/corridors.py
# """
# Corridor generation utilities.

# Key functions:
# - add_travel_time(G, default_speeds=None)
# - generate_k_corridors(G, origin_point, dest_point, k=5)
# - sort_and_score_corridors(corridors, scoring_weights=None)
# - save_corridors_summary(corridors, output_path)
# """

# import json
# import os
# from typing import List, Tuple, Dict, Any

# import networkx as nx
# import osmnx as ox

# # default speeds (kph) for missing speed/maxspeed data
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


# # ------------------- helper: collapse multigraph -> simple DiGraph -------------------

# def to_weighted_digraph_from_multigraph(G: nx.Graph, weight_attr: str = "travel_time") -> nx.DiGraph:
#     """
#     Convert a MultiGraph/MultiDiGraph to a simple DiGraph where each (u,v) edge
#     has attribute 'weight' equal to the minimum weight_attr among parallel edges.
#     This DiGraph is suitable for algorithms that don't support MultiGraphs.
#     """
#     H = nx.DiGraph()
#     H.add_nodes_from(G.nodes(data=True))

#     # iterate over all edges in the multigraph and keep best (min) weight per (u,v)
#     for u, v, data in G.edges(data=True):
#         w = data.get(weight_attr)
#         if w is None:
#             continue
#         if H.has_edge(u, v):
#             if w < H[u][v]["weight"]:
#                 H[u][v]["weight"] = w
#         else:
#             H.add_edge(u, v, weight=w)
#     return H


# # ------------------- k-shortest (Yen-like via networkx.shortest_simple_paths) -------------------

# def k_shortest_paths_by_time(G: nx.Graph, source: int, target: int, k: int = 5) -> List[List[int]]:
#     """
#     Return up to k shortest simple paths by 'travel_time' between source and target.
#     Converts multigraph -> simple DiGraph using min travel_time among parallel edges.
#     """
#     # ensure travel_time exists
#     if not any("travel_time" in d for _, _, d in G.edges(data=True)):
#         G = add_travel_time(G)

#     # Convert to DiGraph with weight attribute 'weight'
#     H = to_weighted_digraph_from_multigraph(G, weight_attr="travel_time")

#     if source not in H or target not in H:
#         raise ValueError("Source or target node not present in simplified graph.")

#     gen = nx.shortest_simple_paths(H, source, target, weight="weight")
#     paths = []
#     try:
#         for _ in range(k):
#             p = next(gen)
#             paths.append(p)
#     except StopIteration:
#         pass
#     return paths


# # ------------------- path statistics & scoring -------------------

# def path_stats(G: nx.Graph, path: List[int]) -> Dict[str, Any]:
#     """
#     Compute summary stats for a path using the original multigraph G:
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
#         v = path[i + 1]
#         edges = G.get_edge_data(u, v)
#         if edges is None:
#             edges = G.get_edge_data(v, u)
#             if edges is None:
#                 continue

#         best = None
#         if isinstance(edges, dict):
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
#         "intersections": intersections,
#     }


# def generate_k_corridors(G: nx.Graph, origin_point: Tuple[float, float], dest_point: Tuple[float, float], k: int = 5):
#     """
#     High-level: find nearest nodes to origin/dest, generate k paths and return list of dicts {nodes, stats}.
#     origin_point/dest_point are (lat, lon). We use osmnx.nearest_nodes to get source & target.
#     """
#     try:
#         source = ox.nearest_nodes(G, origin_point[1], origin_point[0])
#         target = ox.nearest_nodes(G, dest_point[1], dest_point[0])
#     except Exception:
#         try:
#             source = ox.distance.nearest_nodes(G, origin_point[1], origin_point[0])
#             target = ox.distance.nearest_nodes(G, dest_point[1], dest_point[0])
#         except Exception:
#             raise RuntimeError("Failed to determine nearest nodes for origin/destination.")

#     paths = k_shortest_paths_by_time(G, source, target, k=k)
#     corridors = []
#     for p in paths:
#         stats = path_stats(G, p)
#         corridors.append({"nodes": p, "stats": stats})
#     return corridors


# def sort_and_score_corridors(corridors: List[Dict[str, Any]], scoring_weights: Dict[str, float] = None):
#     """
#     Score corridors using a weighted sum of normalized features.
#     Default weights (you can tune): travel_time 0.6, length 0.2, intersections 0.2
#     Returns corridors sorted ascending by score (lower better).
#     Each corridor dict gets corridor['score'] added.
#     """
#     if scoring_weights is None:
#         scoring_weights = {"travel_time": 0.6, "length": 0.2, "intersections": 0.2}

#     times = [c["stats"]["total_travel_time_s"] for c in corridors]
#     lengths = [c["stats"]["total_length_m"] for c in corridors]
#     inters = [c["stats"]["intersections"] for c in corridors]

#     def normalize(lst):
#         if not lst:
#             return []
#         mn = min(lst)
#         mx = max(lst)
#         if mx == mn:
#             return [1.0 for _ in lst]
#         return [(v - mn) / (mx - mn) for v in lst]

#     norm_t = normalize(times)
#     norm_l = normalize(lengths)
#     norm_i = normalize(inters)

#     for i, c in enumerate(corridors):
#         score = (scoring_weights.get("travel_time", 0.6) * (norm_t[i] if norm_t else 0) +
#                  scoring_weights.get("length", 0.2) * (norm_l[i] if norm_l else 0) +
#                  scoring_weights.get("intersections", 0.2) * (norm_i[i] if norm_i else 0))
#         c["score"] = float(score)

#     corridors_sorted = sorted(corridors, key=lambda x: x["score"])
#     return corridors_sorted


# def save_corridors_summary(corridors: List[Dict[str, Any]], output_path: str):
#     os.makedirs(os.path.dirname(output_path), exist_ok=True)
#     with open(output_path, "w", encoding="utf-8") as f:
#         json.dump(corridors, f, indent=2)
#     return output_path







































# mapdata/corridors.py
"""
Corridor generation utilities (with optional iterative penalization for diversity).

Key functions:
- add_travel_time(G, default_speeds=None)
- generate_k_corridors(G, origin_point, dest_point, k=5, diversify=False, penalty_factor=2.0)
- sort_and_score_corridors(corridors, scoring_weights=None)
- save_corridors_summary(corridors, output_path)
"""

import json
import os
import copy
from typing import List, Tuple, Dict, Any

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
        w = data.get(weight_attr)
        if w is None:
            continue
        if H.has_edge(u, v):
            if w < H[u][v]["weight"]:
                H[u][v]["weight"] = w
        else:
            H.add_edge(u, v, weight=w)
    return H


# ------------------- k-shortest (simple path) -------------------

def k_shortest_paths_by_time_simple(H: nx.DiGraph, source: int, target: int, k: int = 5) -> List[List[int]]:
    """
    Run on a simple DiGraph H (with 'weight' attributes). Returns up to k shortest simple paths.
    """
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

def path_stats(G: nx.Graph, path: List[int]) -> Dict[str, Any]:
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
        edges = G.get_edge_data(u, v)
        if edges is None:
            edges = G.get_edge_data(v, u)
            if edges is None:
                continue

        best = None
        if isinstance(edges, dict):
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


def generate_k_corridors(
    G: nx.Graph,
    origin_point: Tuple[float, float],
    dest_point: Tuple[float, float],
    k: int = 5,
    diversify: bool = False,
    penalty_factor: float = 2.0,
):
    """
    High-level: find nearest nodes to origin/dest, generate k paths and return list of dicts {nodes, stats}.
    If diversify=True, use iterative edge-penalization on a copy of G to force different alternatives.
    penalty_factor multiplies travel_time on used edges (>=1.0).
    """
    # ensure travel_time exists on original graph (used for stats)
    if not any("travel_time" in d for _, _, d in G.edges(data=True)):
        add_travel_time(G)

    # determine source & target using osmnx with fallbacks
    try:
        source = ox.nearest_nodes(G, origin_point[1], origin_point[0])
        target = ox.nearest_nodes(G, dest_point[1], dest_point[0])
    except Exception:
        try:
            source = ox.distance.nearest_nodes(G, origin_point[1], origin_point[0])
            target = ox.distance.nearest_nodes(G, dest_point[1], dest_point[0])
        except Exception:
            raise RuntimeError("Failed to determine nearest nodes for origin/destination.")

    corridors = []

    if not diversify:
        # simple path generation: convert to DiGraph and get top-k
        H = to_weighted_digraph_from_multigraph(G, weight_attr="travel_time")
        paths = k_shortest_paths_by_time_simple(H, source, target, k=k)
        for p in paths:
            stats = path_stats(G, p)
            corridors.append({"nodes": p, "stats": stats})
        return corridors

    # diversify=True: iterative penalization on a copy of the graph used for shortest path search
    G_search = copy.deepcopy(G)
    # ensure travel_time on search graph
    add_travel_time(G_search)

    found = 0
    attempts = 0
    max_attempts = k * 5  # guard against infinite loops if new paths impossible

    while found < k and attempts < max_attempts:
        attempts += 1
        # convert current search graph to simple DiGraph with best weights
        H = to_weighted_digraph_from_multigraph(G_search, weight_attr="travel_time")
        if source not in H or target not in H:
            break
        # get the single best path now
        try:
            gen = nx.shortest_simple_paths(H, source, target, weight="weight")
            p = next(gen)
        except Exception:
            break

        # if identical to last found path (very unlikely) skip
        if any(p == c["nodes"] for c in corridors):
            # penalize this path a bit and continue
            for i in range(len(p) - 1):
                u, v = p[i], p[i + 1]
                # penalize all parallel edges between u,v in G_search
                edges = G_search.get_edge_data(u, v)
                if edges is None:
                    edges = G_search.get_edge_data(v, u)
                    if edges is None:
                        continue
                if isinstance(edges, dict):
                    for key, data in edges.items():
                        if "travel_time" in data and data["travel_time"] not in (None, float("inf")):
                            data["travel_time"] = float(data["travel_time"]) * penalty_factor
                else:
                    if "travel_time" in edges and edges["travel_time"] not in (None, float("inf")):
                        edges["travel_time"] = float(edges["travel_time"]) * penalty_factor
            continue

        # compute stats on original graph (so values are realistic)
        stats = path_stats(G, p)
        corridors.append({"nodes": p, "stats": stats})
        found += 1

        # penalize edges used in p on G_search so next path avoids them
        for i in range(len(p) - 1):
            u, v = p[i], p[i + 1]
            edges = G_search.get_edge_data(u, v)
            if edges is None:
                edges = G_search.get_edge_data(v, u)
                if edges is None:
                    continue
            if isinstance(edges, dict):
                for key, data in edges.items():
                    if "travel_time" in data and data["travel_time"] not in (None, float("inf")):
                        data["travel_time"] = float(data["travel_time"]) * penalty_factor
            else:
                if "travel_time" in edges and edges["travel_time"] not in (None, float("inf")):
                    edges["travel_time"] = float(edges["travel_time"]) * penalty_factor

    return corridors


def sort_and_score_corridors(corridors: List[Dict[str, Any]], scoring_weights: Dict[str, float] = None):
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
        if not lst:
            return []
        mn = min(lst)
        mx = max(lst)
        if mx == mn:
            return [1.0 for _ in lst]
        return [(v - mn) / (mx - mn) for v in lst]

    norm_t = normalize(times)
    norm_l = normalize(lengths)
    norm_i = normalize(inters)

    for i, c in enumerate(corridors):
        score = (scoring_weights.get("travel_time", 0.6) * (norm_t[i] if norm_t else 0) +
                 scoring_weights.get("length", 0.2) * (norm_l[i] if norm_l else 0) +
                 scoring_weights.get("intersections", 0.2) * (norm_i[i] if norm_i else 0))
        c["score"] = float(score)

    corridors_sorted = sorted(corridors, key=lambda x: x["score"])
    return corridors_sorted


def save_corridors_summary(corridors: List[Dict[str, Any]], output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(corridors, f, indent=2)
    return output_path
