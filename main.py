# main.py
"""
Quantimize CLI (final).
Supports: download, list, visualize, route, corridors, scenario runner script use.
"""

import argparse
import os
import webbrowser

import mapdata.down as md
import mapdata.catalog as mc
import mapdata.visualize as mv
import mapdata.geocode as mg
import mapdata.corridors as mcorr
import mapdata.route as mr

def build_parser():
    parser = argparse.ArgumentParser(description="Quantimize CLI")
    parser.add_argument("-l", "--list", action="store_true", help="List available maps.")
    parser.add_argument("-d", "--download", action="store_true", help="Download map for place")
    parser.add_argument("-n", "--place_name", type=str, help="Place name (e.g., 'Pune, India')")
    parser.add_argument("-t", "--network_type", type=str, help="Network type (drive, walk)")
    parser.add_argument("--visualize", action="store_true", help="Show graph")
    parser.add_argument("--route", action="store_true", help="Compute single route")
    parser.add_argument("--corridors", action="store_true", help="Generate corridors")
    parser.add_argument("--start_lat", type=float)
    parser.add_argument("--start_lon", type=float)
    parser.add_argument("--end_lat", type=float)
    parser.add_argument("--end_lon", type=float)
    parser.add_argument("--start_place", type=str)
    parser.add_argument("--end_place", type=str)
    parser.add_argument("--k_paths", type=int, help="k for corridors")
    parser.add_argument("--diversify", action="store_true")
    parser.add_argument("--penalty", type=float, default=2.0)
    parser.add_argument("--show_times", action="store_true")
    parser.add_argument("--open", action="store_true")
    return parser

def _safe_name(s: str) -> str:
    return s.replace("/", "_").replace(",", "").replace(" ", "_")

def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.list:
        mc.list_maps()
        return

    if args.download:
        if not args.place_name or not args.network_type:
            print("Provide -n and -t")
            return
        md.downmap(args.place_name, args.network_type)
        return

    if args.visualize:
        if not args.place_name or not args.network_type:
            print("Provide -n and -t for visualize")
            return
        mv.visualize_graph(args.place_name, args.network_type, output_html=None, open_in_browser=args.open)
        return

    # resolve coordinates
    def resolve_coords():
        start_lat = args.start_lat
        start_lon = args.start_lon
        end_lat = args.end_lat
        end_lon = args.end_lon
        if (start_lat is None or start_lon is None) and args.start_place:
            lat, lon = mg.geocode_place(args.start_place)
            start_lat = start_lat or lat; start_lon = start_lon or lon
            print(f"Geocoded start_place '{args.start_place}' -> {start_lat}, {start_lon}")
        if (end_lat is None or end_lon is None) and args.end_place:
            lat, lon = mg.geocode_place(args.end_place)
            end_lat = end_lat or lat; end_lon = end_lon or lon
            print(f"Geocoded end_place '{args.end_place}' -> {end_lat}, {end_lon}")
        return start_lat, start_lon, end_lat, end_lon

    if args.route:
        if not args.place_name or not args.network_type:
            print("Provide -n and -t for route")
            return
        start_lat, start_lon, end_lat, end_lon = resolve_coords()
        if not all(v is not None for v in [start_lat, start_lon, end_lat, end_lon]):
            print("Need start/end coords or place names")
            return
        G = mv.load_graph_from_catalog(args.place_name, args.network_type)
        origin = (start_lat, start_lon); dest = (end_lat, end_lon)
        out_html = f"mapdata/downloads/{_safe_name(args.place_name)}_route.html"
        mr.compute_and_save_route(G, origin, dest, output_html=out_html, open_in_browser=args.open)
        print("Saved route map to", out_html)
        return

    if args.corridors:
        if not args.place_name or not args.network_type:
            print("Provide -n and -t for corridors")
            return
        start_lat, start_lon, end_lat, end_lon = resolve_coords()
        if not all(v is not None for v in [start_lat, start_lon, end_lat, end_lon]):
            print("Need start/end coords or place names")
            return
        G = mv.load_graph_from_catalog(args.place_name, args.network_type)
        mcorr.add_travel_time(G)
        origin = (start_lat, start_lon); dest = (end_lat, end_lon)
        k = args.k_paths or 5
        corridors = mcorr.generate_k_corridors(G, origin, dest, k=k, diversify=args.diversify, penalty_factor=args.penalty)
        corridors_scored = mcorr.sort_and_score_corridors(corridors)
        out_summary = f"mapdata/downloads/{_safe_name(args.place_name)}_corridors_summary.json"
        mcorr.save_corridors_summary(corridors_scored, out_summary)
        out_html = f"mapdata/downloads/{_safe_name(args.place_name)}_corridors_all.html"
        mv.visualize_corridors(corridors_scored, G, place_name=args.place_name, network_type=args.network_type, output_html=out_html, open_in_browser=args.open, show_times=args.show_times)
        print("Saved corridors summary to", out_summary)
        return

if __name__ == "__main__":
    main()
