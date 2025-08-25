# # scripts/visualize_all_corridors.py
# import json, os, webbrowser
# from mapdata.visualize import load_graph_from_catalog, center_of_graph
# import folium

# # config
# PLACE = "Pune, India"
# NETWORK = "drive"
# SUMMARY = f"mapdata/downloads/{PLACE.replace(' ','_')}_corridors_summary.json"
# OUT_HTML = f"mapdata/downloads/{PLACE.replace(' ','_')}_all_corridors.html"

# # colors palette (will cycle)
# COLORS = ["red","blue","green","orange","purple","darkred","cadetblue","black"]

# # load summary
# with open(SUMMARY, "r", encoding="utf-8") as f:
#     corridors = json.load(f)

# G = load_graph_from_catalog(PLACE, NETWORK)
# center = center_of_graph(G)
# m = folium.Map(location=center, zoom_start=12, control_scale=True)

# # draw faint background (sample a subset of edges for speed)
# try:
#     nodes_gdf, edges_gdf = __import__("osmnx").graph_to_gdfs(G, nodes=True, edges=True)
#     for e in edges_gdf.iloc[:2000].itertuples():
#         geom = e.geometry
#         if geom is None: continue
#         if hasattr(geom, "geoms"):
#             for part in geom.geoms:
#                 coords = [(y,x) for x,y in part.coords]
#                 folium.PolyLine(coords, weight=1, opacity=0.12).add_to(m)
#         else:
#             coords = [(y,x) for x,y in geom.coords]
#             folium.PolyLine(coords, weight=1, opacity=0.12).add_to(m)
# except Exception:
#     pass

# # draw each corridor
# for i, c in enumerate(corridors):
#     nodes = c.get("nodes", [])
#     coords = []
#     for n in nodes:
#         nd = G.nodes[n]
#         lat = nd.get("y") or nd.get("lat") or nd.get("latitude")
#         lon = nd.get("x") or nd.get("lon") or nd.get("longitude")
#         if lat is None or lon is None: continue
#         coords.append((lat, lon))
#     if not coords: continue
#     color = COLORS[i % len(COLORS)]
#     folium.PolyLine(coords, weight=6, opacity=0.85, color=color,
#                     popup=f"corridor #{i+1} score: {c.get('score', 'N/A')}\nlen_m: {c.get('stats',{}).get('total_length_m'):.1f}" ).add_to(m)
#     # marker for start/end of each corridor (small)
#     folium.CircleMarker(location=coords[0], radius=3, color=color, fill=True).add_to(m)
#     folium.CircleMarker(location=coords[-1], radius=3, color=color, fill=True).add_to(m)

# # add legend (simple)
# legend_html = """
#      <div style="position: fixed; 
#                  bottom: 50px; left: 10px; width: 210px; height: 140px; 
#                  border:2px solid grey; z-index:9999; font-size:14px;
#                  background-color:white; opacity:0.9; padding:8px;">
#      <b>Corridors</b><br>
# """
# for i, c in enumerate(corridors):
#     color = COLORS[i % len(COLORS)]
#     legend_html += f'<i style="background:{color};display:inline-block;width:12px;height:12px;margin-right:6px;"></i> corridor #{i+1} (score {c.get("score","N/A")})<br>'
# legend_html += "</div>"
# m.get_root().html.add_child(folium.Element(legend_html))

# os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
# m.save(OUT_HTML)
# print("Saved all-corridors map to", OUT_HTML)
# webbrowser.open("file://" + os.path.abspath(OUT_HTML))





























# scripts/visualize_all_corridors.py
# Visualize all corridors from the summary JSON on one HTML (multiple colors).
# This script appends the project root to sys.path so "import mapdata" works
# even when running as "python scripts/visualize_all_corridors.py".

import os
import sys
import json
import webbrowser

# ensure project root is on sys.path so we can import mapdata regardless of how script is invoked
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# now safe to import project modules
from mapdata.visualize import load_graph_from_catalog, center_of_graph
import folium
import osmnx as ox

# CONFIG — change place/network if needed
# PLACE = "Pune, India"
# NETWORK = "drive"
# SUMMARY = f"mapdata/downloads/{PLACE.replace(' ','_')}_corridors_summary.json"
# OUT_HTML = f"mapdata/downloads/{PLACE.replace(' ','_')}_all_corridors.html"

PLACE = "Pune, India"
NETWORK = "drive"
# make filename the same way main.py/corridors used it (remove commas, slashes, spaces -> underscores)
safe_place = PLACE.replace("/", "_").replace(",", "").replace(" ", "_")
SUMMARY = f"mapdata/downloads/{safe_place}_corridors_summary.json"
OUT_HTML = f"mapdata/downloads/{safe_place}_all_corridors.html"


# colors palette (will cycle)
COLORS = ["red","blue","green","orange","purple","darkred","cadetblue","black","brown","pink"]

# Load summary
if not os.path.exists(SUMMARY):
    raise FileNotFoundError(f"Corridors summary not found: {SUMMARY}\nRun the --corridors command first.")

with open(SUMMARY, "r", encoding="utf-8") as f:
    corridors = json.load(f)

# Load graph and build base map
G = load_graph_from_catalog(PLACE, NETWORK)
center = center_of_graph(G)
m = folium.Map(location=center, zoom_start=12, control_scale=True)

# draw faint background of edges for context (sample for performance)
try:
    nodes_gdf, edges_gdf = ox.graph_to_gdfs(G, nodes=True, edges=True)
    sample_count = min(len(edges_gdf), 2000)
    for e in edges_gdf.iloc[:sample_count].itertuples():
        geom = e.geometry
        if geom is None:
            continue
        if hasattr(geom, "geoms"):
            for part in geom.geoms:
                coords = [(y,x) for x,y in part.coords]
                folium.PolyLine(coords, weight=1, opacity=0.12).add_to(m)
        else:
            coords = [(y,x) for x,y in geom.coords]
            folium.PolyLine(coords, weight=1, opacity=0.12).add_to(m)
except Exception:
    pass

# draw each corridor in a different color
for i, c in enumerate(corridors):
    nodes = c.get("nodes", [])
    coords = []
    for n in nodes:
        nd = G.nodes.get(n, {})
        lat = nd.get("y") or nd.get("lat") or nd.get("latitude")
        lon = nd.get("x") or nd.get("lon") or nd.get("longitude")
        if lat is None or lon is None:
            continue
        coords.append((lat, lon))
    if not coords:
        continue
    color = COLORS[i % len(COLORS)]
    popup = f"corridor #{i+1} score: {c.get('score', 'N/A')} length_m: {c.get('stats',{}).get('total_length_m',0):.1f}"
    folium.PolyLine(coords, weight=6, opacity=0.85, color=color, popup=popup).add_to(m)
    folium.CircleMarker(location=coords[0], radius=3, color=color, fill=True).add_to(m)
    folium.CircleMarker(location=coords[-1], radius=3, color=color, fill=True).add_to(m)

# legend
legend_html = '<div style="position: fixed; bottom: 50px; left: 10px; width: 240px; height: 160px; border:2px solid grey; z-index:9999; font-size:14px; background-color:white; opacity:0.95; padding:8px;">'
legend_html += "<b>Corridors</b><br>"
for i, c in enumerate(corridors):
    color = COLORS[i % len(COLORS)]
    legend_html += f'<i style="background:{color};display:inline-block;width:12px;height:12px;margin-right:6px;"></i> corridor #{i+1} (score {c.get("score","N/A")})<br>'
legend_html += "</div>"
m.get_root().html.add_child(folium.Element(legend_html))

os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
m.save(OUT_HTML)
print("Saved all-corridors map to", OUT_HTML)
webbrowser.open("file://" + os.path.abspath(OUT_HTML))
