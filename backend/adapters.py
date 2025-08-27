# backend/adapters.py
import csv
import os
import json
from typing import Dict, Tuple, List

from mapdata.speeds import load_speeds_from_csv, apply_speeds_to_graph, save_graphml
from mapdata.visualize import load_graph_from_catalog, add_travel_time
from mapdata.export_corridor import export_corridor_to_plan

def apply_csv_speeds_to_graph(place: str, network: str, csv_path: str):
    G = load_graph_from_catalog(place, network)
    speeds = load_speeds_from_csv(csv_path)
    apply_speeds_to_graph(G, speeds)
    return G

def apply_global_slowdown_graph(place: str, network: str, slow_factor: float = 0.6):
    G = load_graph_from_catalog(place, network)
    add_travel_time(G)
    scale = 1.0 / slow_factor
    if G.is_multigraph():
        for u,v,k,data in G.edges(keys=True,data=True):
            if "travel_time" in data and data["travel_time"] not in (None, float("inf")):
                data["travel_time"] = float(data["travel_time"]) * scale
    else:
        for u,v,data in G.edges(data=True):
            if "travel_time" in data and data["travel_time"] not in (None, float("inf")):
                data["travel_time"] = float(data["travel_time"]) * scale
    return G

def save_graph_copy(G, place, network, suffix="tmp"):
    safe = place.replace(" ", "_").replace(",", "")
    out = f"mapdata/downloads/{safe}_{network}_for_{suffix}.graphml"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    save_graphml(G, out)
    return out

def execute_signal_plan_mock(intersection_list: List[int], plan_meta: Dict):
    commands = []
    for i, inter in enumerate(intersection_list):
        commands.append({
            "intersection": int(inter),
            "action": "set_priority",
            "meta": plan_meta,
            "cmd_id": f"cmd_{inter}_{i}"
        })
    return commands

def export_corridor_for_simulation(place: str, network: str, corridor_obj: dict, out_path: str):
    plan_path = export_corridor_to_plan(place, network, corridor_obj, out_path)
    return plan_path
