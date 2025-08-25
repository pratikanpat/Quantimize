# mapdata/export_corridor.py
"""
Export a selected corridor as a compact JSON "plan" including:
- ordered node ids
- coordinates for each node (lat, lon)
- chosen edge properties between consecutive nodes (length, travel_time, highway)
- corridor stats summary
"""

import json
import os
from typing import Dict, Any

from mapdata.visualize import load_graph_from_catalog

def _get_best_edge_data(G, u, v):
    edges = G.get_edge_data(u, v)
    if edges is None:
        edges = G.get_edge_data(v, u)
        if edges is None:
            return {}
    if isinstance(edges, dict):
        best = min(edges.values(), key=lambda d: d.get("travel_time", float("inf")))
    else:
        best = edges
    return best

def export_corridor_to_plan(place_name: str, network_type: str, corridor_obj: Dict[str, Any], out_path: str):
    """
    corridor_obj: one entry from corridors list (has 'nodes' and 'stats').
    Writes JSON with nodes (id, lat, lon), edges (u,v,length,travel_time,highway), stats.
    """
    G = load_graph_from_catalog(place_name, network_type)
    nodes = corridor_obj.get("nodes", [])
    plan = {"place_name": place_name, "network_type": network_type, "nodes": [], "edges": [], "stats": corridor_obj.get("stats", {})}

    for n in nodes:
        nd = G.nodes[n]
        lat = nd.get("y") or nd.get("lat") or nd.get("latitude")
        lon = nd.get("x") or nd.get("lon") or nd.get("longitude")
        plan["nodes"].append({"id": int(n), "lat": lat, "lon": lon})

    for i in range(len(nodes) - 1):
        u = nodes[i]
        v = nodes[i+1]
        best = _get_best_edge_data(G, u, v)
        plan["edges"].append({
            "u": int(u),
            "v": int(v),
            "length_m": float(best.get("length", 0.0)),
            "travel_time_s": float(best.get("travel_time", 0.0)),
            "highway": best.get("highway")
        })

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2)
    return out_path
