# mapdata/speeds.py
import csv
from typing import Dict, Tuple
import os

def load_speeds_from_csv(path: str):
    """
    CSV format: u,v,speed_kph (u and v are node ids)
    returns dict {(u,v): speed_kph}
    """
    speeds = {}
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            u = int(row.get("u") or row.get("u_id") or row.get("u_node"))
            v = int(row.get("v") or row.get("v_id") or row.get("v_node"))
            sp = float(row.get("speed_kph") or row.get("speed"))
            speeds[(u, v)] = sp
    return speeds

def apply_speeds_to_graph(G, speeds: Dict[Tuple[int,int], float]):
    # apply to edges; if not present ignore
    for (u,v), sp in speeds.items():
        if G.has_edge(u,v):
            ed = G.get_edge_data(u, v)
            if ed:
                # for multigraph, update each parallel edge
                if isinstance(ed, dict):
                    for k, data in ed.items():
                        data['speed_kph'] = sp
                        # recompute travel_time if length present
                        if 'length' in data:
                            mps = sp * 1000.0 / 3600.0
                            data['travel_time'] = data['length'] / max(0.1, mps)
                else:
                    ed['speed_kph'] = sp
                    if 'length' in ed:
                        mps = sp * 1000.0 / 3600.0
                        ed['travel_time'] = ed['length'] / max(0.1, mps)
    return G

def save_graphml(G, path):
    import osmnx as ox
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ox.save_graphml(G, filepath=path)
    return path
