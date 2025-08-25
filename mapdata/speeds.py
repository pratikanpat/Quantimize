# mapdata/speeds.py
"""
Simple mock speed injector.

CSV format:
u,v,speed_kph
12345,12346,30
...

This will set 'speed_kph' on matching edges (u->v and v->u if present) and recompute travel_time.
"""

import csv
import os
from typing import Dict, Tuple

from mapdata.visualize import load_graph_from_catalog, add_travel_time

def load_speeds_from_csv(csv_path: str) -> Dict[Tuple[int,int], float]:
    speeds = {}
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            try:
                u = int(r.get("u") or r.get("from") or r.get("node_u"))
                v = int(r.get("v") or r.get("to") or r.get("node_v"))
                s = float(r.get("speed_kph") or r.get("speed") or r.get("speed_kmh"))
                speeds[(u, v)] = s
            except Exception:
                # skip invalid rows
                continue
    return speeds

def apply_speeds_to_graph(G, speeds: Dict[Tuple[int,int], float], default_speeds=None):
    """
    Apply speeds mapping to G: set 'speed_kph' on matching edges and recompute 'travel_time' for updated edges.
    """
    if default_speeds is None:
        default_speeds = None

    # apply speeds
    for (u, v), speed_kph in speeds.items():
        if G.has_edge(u, v):
            data = G.get_edge_data(u, v)
            if isinstance(data, dict):
                for key, edge_attr in data.items():
                    edge_attr['speed_kph'] = speed_kph
                    # update travel_time if length available
                    length = edge_attr.get('length')
                    if length:
                        speed_mps = max(0.1, float(speed_kph) * 1000.0 / 3600.0)
                        edge_attr['travel_time'] = length / speed_mps
            else:
                data['speed_kph'] = speed_kph
                length = data.get('length')
                if length:
                    speed_mps = max(0.1, float(speed_kph) * 1000.0 / 3600.0)
                    data['travel_time'] = length / speed_mps
        # if reverse edge exists, also set it
        if G.has_edge(v, u):
            data = G.get_edge_data(v, u)
            if isinstance(data, dict):
                for key, edge_attr in data.items():
                    edge_attr['speed_kph'] = speed_kph
                    length = edge_attr.get('length')
                    if length:
                        speed_mps = max(0.1, float(speed_kph) * 1000.0 / 3600.0)
                        edge_attr['travel_time'] = length / speed_mps
            else:
                data['speed_kph'] = speed_kph
                length = data.get('length')
                if length:
                    speed_mps = max(0.1, float(speed_kph) * 1000.0 / 3600.0)
                    data['travel_time'] = length / speed_mps

    # ensure any edges that didn't get speeds still have travel_time
    add_travel_time(G, default_speeds=default_speeds)
    return G

def save_graphml(G, out_path):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    import osmnx as ox
    ox.save_graphml(G, filepath=out_path)
    return out_path
