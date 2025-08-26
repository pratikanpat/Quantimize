#!/usr/bin/env python3
# scripts/run_scenario.py
"""
Run a corridor-generation scenario:
- baseline: compute k corridors with current graph speeds
- scenario: apply either a global slowdown (rush_hour) or a CSV of edge speeds, then recompute
- output: saves JSON summaries and combined HTMLs, prints comparison table
"""

import os
import sys
import argparse
import json
import math
import webbrowser
from typing import Dict, Tuple

# ensure project root on sys.path if script run from scripts/
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from mapdata.visualize import load_graph_from_catalog, add_travel_time
import mapdata.corridors as mcorr
import mapdata.geocode as mg
import mapdata.speeds as mspeeds
import mapdata.visualize as mv


def _safe_name(s: str) -> str:
    return s.replace("/", "_").replace(",", "").replace(" ", "_")


def apply_global_slowdown(G, slow_factor: float = 0.6):
    """
    Reduce effective speeds by slow_factor across the graph.

    Implementation:
      - First ensure 'travel_time' exists on every edge (add_travel_time).
      - Then scale travel_time by 1/slow_factor (since new_time = old_time / slow_factor).
    This avoids needing to infer or set speed_kph and is robust for all graphs.
    """
    if slow_factor <= 0 or slow_factor > 1:
        raise ValueError("slow_factor must be in (0, 1].")

    # ensure travel_time exists
    add_travel_time(G)

    # scale travel_time for all edges
    scale = 1.0 / slow_factor
    if G.is_multigraph():
        for u, v, k, data in G.edges(keys=True, data=True):
            if "travel_time" in data and data["travel_time"] not in (None, float("inf")):
                data["travel_time"] = float(data["travel_time"]) * scale
    else:
        for u, v, data in G.edges(data=True):
            if "travel_time" in data and data["travel_time"] not in (None, float("inf")):
                data["travel_time"] = float(data["travel_time"]) * scale

    return G


def run_corridor_generation(G, origin, dest, k=5, weights=None):
    """Generate and score corridors returning sorted list."""
    mcorr.add_travel_time(G)  # ensure travel_time present
    corridors = mcorr.generate_k_corridors(G, origin, dest, k=k)
    if weights is None:
        weights = {"travel_time": 0.6, "length": 0.2, "intersections": 0.2}
    corridors_scored = mcorr.sort_and_score_corridors(corridors, scoring_weights=weights)
    return corridors_scored


def print_summary(corridors, caption="Corridors"):
    print(f"\n--- {caption} ---")
    for i, c in enumerate(corridors, start=1):
        stats = c.get("stats", {})
        mins = stats.get("total_travel_time_s", 0) / 60.0
        km = stats.get("total_length_m", 0) / 1000.0
        score = c.get("score", None)
        print(f"#{i}: {mins:.2f} min, {km:.2f} km, score={score:.3f}")
    print("--- end ---\n")


def compare_best(baseline, scenario):
    b0 = baseline[0]["stats"]
    s0 = scenario[0]["stats"]
    bmin = b0["total_travel_time_s"] / 60.0
    smin = s0["total_travel_time_s"] / 60.0
    bkm = b0["total_length_m"] / 1000.0
    skm = s0["total_length_m"] / 1000.0
    pct_time = (smin - bmin) / bmin * 100 if bmin > 0 else float("inf")
    pct_dist = (skm - bkm) / bkm * 100 if bkm > 0 else float("inf")
    print("BEST PATH COMPARISON")
    print(f"Baseline best: {bmin:.2f} min, {bkm:.2f} km")
    print(f"Scenario best: {smin:.2f} min, {skm:.2f} km")
    print(f"Time change: {pct_time:+.1f} %   Distance change: {pct_dist:+.1f} %\n")


def save_summary_and_html(corridors, G, place, network, suffix, show_times=True, open_html=False):
    safe = _safe_name(place)
    summary_path = f"mapdata/downloads/{safe}_corridors_summary_{suffix}.json"
    html_path = f"mapdata/downloads/{safe}_corridors_all_{suffix}.html"
    mcorr.save_corridors_summary(corridors, summary_path)
    mv.visualize_corridors(corridors, G, place_name=place, network_type=network, output_html=html_path, open_in_browser=open_html, show_times=show_times)
    return summary_path, html_path


def resolve_coords(args):
    # precedence: explicit coords > place names
    start_lat = args.start_lat
    start_lon = args.start_lon
    end_lat = args.end_lat
    end_lon = args.end_lon

    if (start_lat is None or start_lon is None) and args.start_place:
        lat, lon = mg.geocode_place(args.start_place)
        start_lat = start_lat or lat
        start_lon = start_lon or lon

    if (end_lat is None or end_lon is None) and args.end_place:
        lat, lon = mg.geocode_place(args.end_place)
        end_lat = end_lat or lat
        end_lon = end_lon or lon

    return (start_lat, start_lon), (end_lat, end_lon)


def parse_args():
    p = argparse.ArgumentParser(description="Run corridor scenario (baseline vs slowed scenario).")
    p.add_argument("--place", required=True, help="Place (catalog name), e.g. 'Pune, India'")
    p.add_argument("--network", required=True, help="Network type, e.g. drive")
    # start/end via place or coords
    p.add_argument("--start_place", help="Start place (for geocoding)")
    p.add_argument("--end_place", help="End place (for geocoding)")
    p.add_argument("--start_lat", type=float, help="Start latitude")
    p.add_argument("--start_lon", type=float, help="Start longitude")
    p.add_argument("--end_lat", type=float, help="End latitude")
    p.add_argument("--end_lon", type=float, help="End longitude")
    p.add_argument("--k", type=int, default=5, help="Number of corridors to generate")
    p.add_argument("--scenario", choices=["rush_hour", "csv"], default="rush_hour", help="Scenario type")
    p.add_argument("--slow_factor", type=float, default=0.6, help="Global speed multiplier for rush_hour (0-1, e.g. 0.6)")
    p.add_argument("--csv", help="CSV path for scenario speeds (u,v,speed_kph)")
    p.add_argument("--open", action="store_true", help="Open generated HTMLs in browser")
    return p.parse_args()


def main():
    args = parse_args()

    place = args.place
    network = args.network

    # resolve coords
    origin_coords, dest_coords = resolve_coords(args)
    if not all(origin_coords) or not all(dest_coords):
        print("Failed to resolve start/end coordinates. Provide coords or start_place/end_place.")
        return

    # load graph
    try:
        G_orig = load_graph_from_catalog(place, network)
    except Exception as e:
        print("Failed to load graph:", e)
        return

    # baseline corridors
    print("Computing baseline corridors...")
    weights = {"travel_time": 0.6, "length": 0.2, "intersections": 0.2}
    baseline_corrs = run_corridor_generation(G_orig.copy(), origin_coords, dest_coords, k=args.k, weights=weights)
    print_summary(baseline_corrs, caption="Baseline corridors summary")
    b_summary, b_html = save_summary_and_html(baseline_corrs, G_orig, place, network, suffix="baseline", show_times=True, open_html=False)
    print("Baseline saved:", b_summary, b_html)

    # prepare scenario: make a deep copy of graph (so we don't mutate original)
    import copy
    G_scen = copy.deepcopy(G_orig)

    if args.scenario == "rush_hour":
        print(f"Applying global slowdown factor {args.slow_factor} (rush hour scenario)...")
        apply_global_slowdown(G_scen, slow_factor=args.slow_factor)
    elif args.scenario == "csv":
        if not args.csv:
            print("CSV scenario selected but --csv not provided.")
            return
        if not os.path.exists(args.csv):
            print("CSV file not found:", args.csv)
            return
        speeds = mspeeds.load_speeds_from_csv(args.csv)
        print(f"Applying speeds from CSV to {len(speeds)} edges...")
        mspeeds.apply_speeds_to_graph(G_scen, speeds)
    else:
        print("Unknown scenario:", args.scenario)
        return

    # compute scenario corridors
    print("Computing scenario corridors...")
    scenario_corrs = run_corridor_generation(G_scen, origin_coords, dest_coords, k=args.k, weights=weights)
    print_summary(scenario_corrs, caption=f"Scenario ({args.scenario}) corridors summary")
    s_summary, s_html = save_summary_and_html(scenario_corrs, G_scen, place, network, suffix=args.scenario, show_times=True, open_html=False)
    print("Scenario saved:", s_summary, s_html)

    # compare best
    compare_best(baseline_corrs, scenario_corrs)

    # optionally open both HTMLs
    if args.open:
        webbrowser.open("file://" + os.path.abspath(b_html))
        webbrowser.open("file://" + os.path.abspath(s_html))


if __name__ == "__main__":
    main()
