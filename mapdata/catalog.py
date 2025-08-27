# mapdata/catalog.py
import os
import json

catt = "mapdata/catalog.json"

def creatcatt():
    if not os.path.exists(catt):
        with open(catt, 'w') as f:
            json.dump({}, f)

def list_maps():
    creatcatt()
    with open(catt, 'r') as f:
        catalog = json.load(f)
        if not catalog:
            print("No maps available in the catalog.")
            return
        print("-" * 40)
        for place, details in catalog.items():
            print(f"Place: {place}")
            print(f"  Network Type: {details['network_type']}")
            print(f"  Map File: {details['mapfile']}")
            print(f"  Nodes: {details['nodes']}, Edges: {details['edges']}")
            print("-" * 40)

def check_map_exists(place_name, network_type):
    creatcatt()
    with open(catt, 'r') as f:
        catalog = json.load(f)
        if place_name in catalog:
            if catalog[place_name]["network_type"] == network_type:
                return True
    return False

def add_to_catt(place_name, network_type, mapfilepath, nodes, edges):
    creatcatt()
    with open(catt, 'r+') as f:
        catalog = json.load(f)
        catalog[place_name] = {
            "network_type": network_type,
            "mapfile": mapfilepath,
            "nodes": nodes,
            "edges": edges
        }
        f.seek(0)
        json.dump(catalog, f)
        f.truncate()
