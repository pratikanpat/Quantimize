# mapdata/corridors.py
import json
import os
import copy
from typing import List, Tuple, Dict, Any

import networkx as nx
import osmnx as ox

DEFAULT_SPEEDS = {
    "motorway": 80, "trunk": 70, "primary": 60, "secondary": 50,
    "tertiary": 40, "residential": 30, "service": 20, None: 30
}

def add_travel_time(G, default_speeds=None):
    if default_speeds is None:
        default_speeds = DEFAULT_SPEEDS
    if G.is_multigraph():
        for u, v, k, data in G.edges(keys=True, data=True):
            length = data.get("length")
            if length is None:
                data["travel_time"] = float("inf"); continue
            speed_kph = None
            if "speed_kph" in data:
                try: speed_kph = float(data["speed_kph"])
                except: speed_kph = None
            elif "maxspeed" in data:
                try: speed_kph = float(str(data["maxspeed"]).split()[0])
                except: speed_kph = None
            if speed_kph is None:
                hw = data.get("highway")
                if isinstance(hw, list): hw = hw[0]
                speed_kph = default_speeds.get(hw, default_speeds.get(None))
            speed_mps = max(0.1, float(speed_kph) * 1000.0 / 3600.0)
            data["travel_time"] = length / speed_mps
    else:
        for u, v, data in G.edges(data=True):
            length = data.get("length")
            if length is None:
                data["travel_time"] = float("inf"); continue
            speed_kph = None
            if "speed_kph" in data:
                try: speed_kph = float(data["speed_kph"])
                except: speed_kph = None
            elif "maxspeed" in data:
                try: speed_kph = float(str(data["maxspeed"]).split()[0])
                except: speed_kph = None
            if speed_kph is None:
                hw = data.get("highway")
                if isinstance(hw, list): hw = hw[0]
                speed_kph = default_speeds.get(hw, default_speeds.get(None))
            speed_mps = max(0.1, float(speed_kph) * 1000.0 / 3600.0)
            data["travel_time"] = length / speed_mps
    return G

def to_weighted_digraph_from_multigraph(G, weight_attr="travel_time"):
    H = nx.DiGraph()
    H.add_nodes_from(G.nodes(data=True))
    for u, v, data in G.edges(data=True):
        w = data.get(weight_attr)
        if w is None: continue
        if H.has_edge(u, v):
            if w < H[u][v]["weight"]:
                H[u][v]["weight"] = w
        else:
            H.add_edge(u, v, weight=w)
    return H

def k_shortest_paths_by_time_simple(H, source, target, k=5):
    gen = nx.shortest_simple_paths(H, source, target, weight="weight")
    paths = []
    try:
        for _ in range(k):
            p = next(gen)
            paths.append(p)
    except StopIteration:
        pass
    return paths

def path_stats(G, path):
    total_length = 0.0; total_time = 0.0; num_edges = 0; intersections = 0
    for i in range(len(path)-1):
        u = path[i]; v = path[i+1]
        edges = G.get_edge_data(u, v)
        if edges is None:
            edges = G.get_edge_data(v, u)
            if edges is None: continue
        best = None
        if isinstance(edges, dict):
            best = min(edges.values(), key=lambda d: d.get("travel_time", float("inf")))
        else:
            best = edges
        length = best.get("length", 0.0)
        t = best.get("travel_time", 0.0)
        total_length += length; total_time += t; num_edges += 1
    for n in path:
        if G.degree(n) > 2: intersections += 1
    avg_speed_kph = (total_length/total_time*3.6) if total_time>0 else 0.0
    return {"total_length_m": total_length, "total_travel_time_s": total_time, "num_nodes": len(path), "num_edges": num_edges, "avg_speed_kph": avg_speed_kph, "intersections": intersections}

def generate_k_corridors(G, origin_point, dest_point, k=5, diversify=False, penalty_factor=2.0):
    if not any("travel_time" in d for _, _, d in G.edges(data=True)):
        add_travel_time(G)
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
        H = to_weighted_digraph_from_multigraph(G, weight_attr="travel_time")
        paths = k_shortest_paths_by_time_simple(H, source, target, k=k)
        for p in paths:
            stats = path_stats(G, p)
            corridors.append({"nodes": p, "stats": stats})
        return corridors
    G_search = copy.deepcopy(G)
    add_travel_time(G_search)
    found = 0; attempts = 0; max_attempts = k*5
    while found < k and attempts < max_attempts:
        attempts += 1
        H = to_weighted_digraph_from_multigraph(G_search, weight_attr="travel_time")
        if source not in H or target not in H: break
        try:
            gen = nx.shortest_simple_paths(H, source, target, weight="weight")
            p = next(gen)
        except Exception:
            break
        if any(p == c["nodes"] for c in corridors):
            for i in range(len(p)-1):
                u, v = p[i], p[i+1]
                edges = G_search.get_edge_data(u, v)
                if edges is None:
                    edges = G_search.get_edge_data(v, u)
                    if edges is None: continue
                if isinstance(edges, dict):
                    for key,data in edges.items():
                        if "travel_time" in data and data["travel_time"] not in (None, float("inf")):
                            data["travel_time"] = float(data["travel_time"]) * penalty_factor
                else:
                    if "travel_time" in edges and edges["travel_time"] not in (None, float("inf")):
                        edges["travel_time"] = float(edges["travel_time"]) * penalty_factor
            continue
        stats = path_stats(G, p)
        corridors.append({"nodes": p, "stats": stats})
        found += 1
        for i in range(len(p)-1):
            u, v = p[i], p[i+1]
            edges = G_search.get_edge_data(u, v)
            if edges is None:
                edges = G_search.get_edge_data(v, u)
                if edges is None: continue
            if isinstance(edges, dict):
                for key,data in edges.items():
                    if "travel_time" in data and data["travel_time"] not in (None, float("inf")):
                        data["travel_time"] = float(data["travel_time"]) * penalty_factor
            else:
                if "travel_time" in edges and edges["travel_time"] not in (None, float("inf")):
                    edges["travel_time"] = float(edges["travel_time"]) * penalty_factor
    return corridors

def sort_and_score_corridors(corridors, scoring_weights=None):
    if scoring_weights is None:
        scoring_weights = {"travel_time": 0.6, "length": 0.2, "intersections": 0.2}
    times = [c["stats"]["total_travel_time_s"] for c in corridors]
    lengths = [c["stats"]["total_length_m"] for c in corridors]
    inters = [c["stats"]["intersections"] for c in corridors]
    def normalize(lst):
        if not lst: return []
        mn = min(lst); mx = max(lst)
        if mx == mn:
            return [1.0 for _ in lst]
        return [(v - mn) / (mx - mn) for v in lst]
    norm_t = normalize(times); norm_l = normalize(lengths); norm_i = normalize(inters)
    for i, c in enumerate(corridors):
        score = (scoring_weights.get("travel_time",0.6)*(norm_t[i] if norm_t else 0) +
                 scoring_weights.get("length",0.2)*(norm_l[i] if norm_l else 0) +
                 scoring_weights.get("intersections",0.2)*(norm_i[i] if norm_i else 0))
        c["score"] = float(score)
    corridors_sorted = sorted(corridors, key=lambda x: x["score"])
    return corridors_sorted

def save_corridors_summary(corridors, output_path):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(corridors, f, indent=2)
    return output_path
