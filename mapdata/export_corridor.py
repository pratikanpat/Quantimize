# mapdata/export_corridor.py
import json, os
from mapdata.visualize import _linestring_to_coords

def export_corridor_to_plan(place, network, corridor_obj, out_path):
    """
    Create a small JSON plan with node IDs and coordinates that can be converted
    to SUMO later. corridor_obj should contain "nodes" and "stats".
    """
    plan = {"place": place, "network": network, "nodes": corridor_obj.get("nodes", []), "stats": corridor_obj.get("stats", {})}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2)
    return out_path
