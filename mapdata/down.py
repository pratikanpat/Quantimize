# mapdata/down.py
import os
import osmnx as ox
import mapdata.catalog as mc
from mapdata.visualize import add_travel_time

def creat_dir():
    if not os.path.exists("mapdata/downloads"):
        os.makedirs("mapdata/downloads")

def downmap(place_name, network_type):
    creat_dir()
    if mc.check_map_exists(place_name, network_type):
        print(f"Map for {place_name} with network type '{network_type}' already exists.")
        return
    print(f"Downloading map data for {place_name} with network type '{network_type}'...")
    G = ox.graph_from_place(place_name, network_type=network_type)
    # add travel_time before saving so graphml has travel_time attribute
    add_travel_time(G)
    safe = place_name.replace(",", "").replace(" ", "_")
    filepath = f"mapdata/downloads/{place_name}_{network_type}_network.graphml"
    ox.save_graphml(G, filepath=filepath)
    print(f"Graph data for {place_name} saved successfully to '{filepath}'")
    print(f"Nodes: {len(G.nodes())}, Edges: {len(G.edges())}")
    mc.add_to_catt(place_name, network_type, filepath, len(G.nodes()), len(G.edges()))
