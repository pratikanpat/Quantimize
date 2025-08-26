# # main.py
# """
# Quantimize CLI
# - list maps
# - download maps
# - visualize maps / compute single shortest path
# - generate corridors and visualize all corridors (combined HTML showing all + best)
# """
# import argparse
# import webbrowser
# import os

# import mapdata.down as md
# import mapdata.catalog as mc
# import mapdata.visualize as mv
# import mapdata.geocode as mg
# import mapdata.corridors as mcorr


# def build_parser():
#     parser = argparse.ArgumentParser(
#         description="Quantimize — download, visualize, and generate corridors on maps.",
#         epilog=(
#             "Example usage:\n"
#             "  python main.py --list\n"
#             "  python main.py -d -n 'Pune, India' -t drive\n"
#             "  python main.py --corridors -n 'Pune, India' -t drive --start_place 'Wagholi, Pune' --end_place 'Pune Municipal Corporation, Pune' --k_paths 5\n"
#         )
#     )

#     # basic operations
#     parser.add_argument("-l", "--list", action="store_true", help="List all available maps.")
#     parser.add_argument("-d", "--download", action="store_true", help="Download the map data.")
#     parser.add_argument("-n", "--place_name", type=str, help="Name of the place to operate on (e.g., 'Pune, India').")
#     parser.add_argument("-t", "--network_type", type=str, help="Network type (e.g., 'drive', 'walk').")

#     # visualization & routing
#     parser.add_argument("--visualize", action="store_true", help="Create interactive HTML visualization of the map (graph only).")
#     parser.add_argument("--output", type=str, help="Optional output HTML file path for visualization.")
#     parser.add_argument("--sample_edges", type=int, help="If graph is huge, draw only first N edges (performance).")

#     # coordinates (explicit)
#     parser.add_argument("--start_lat", type=float, help="Start latitude for path visualization.")
#     parser.add_argument("--start_lon", type=float, help="Start longitude for path visualization.")
#     parser.add_argument("--end_lat", type=float, help="End latitude for path visualization.")
#     parser.add_argument("--end_lon", type=float, help="End longitude for path visualization.")

#     # geocode by place name
#     parser.add_argument("--start_place", type=str, help="Start place name (e.g., 'Wagholi, Pune').")
#     parser.add_argument("--end_place", type=str, help="End place name (e.g., 'Pune Municipal Corporation, Pune').")

#     # corridors / k-shortest (single integrated command)
#     parser.add_argument("--corridors", action="store_true", help="Generate k-shortest corridors between start and end and produce combined HTML showing all corridors + best.")
#     parser.add_argument("--k_paths", type=int, help="Number of k-shortest paths to generate (default 5).")

#     # scoring weights for corridors (optional)
#     parser.add_argument("--weight_time", type=float, default=0.6, help="Weight for travel time in corridor scoring (default 0.6).")
#     parser.add_argument("--weight_length", type=float, default=0.2, help="Weight for length in corridor scoring (default 0.2).")
#     parser.add_argument("--weight_intersections", type=float, default=0.2, help="Weight for intersections in corridor scoring (default 0.2).")

#     # display options
#     parser.add_argument("--show_times", action="store_true", help="Show estimated travel time labels for each corridor on the combined map (in minutes).")
#     parser.add_argument("--open", action="store_true", help="Open the output HTML in the default browser after generation (default behavior for visualize/corridor).")

#     return parser


# def _safe_name(s: str) -> str:
#     return s.replace("/", "_").replace(",", "").replace(" ", "_")


# def main():
#     parser = build_parser()
#     args = parser.parse_args()

#     # -- LIST
#     if args.list:
#         mc.list_maps()

#     # -- DOWNLOAD
#     if args.download:
#         if not args.place_name or not args.network_type:
#             print("Please provide both --place_name (-n) and --network_type (-t) to download a map.")
#         else:
#             md.downmap(args.place_name, args.network_type)

#     # -- VISUALIZE (graph or single path)
#     if args.visualize:
#         if not args.place_name or not args.network_type:
#             print("Provide --place_name (-n) and --network_type (-t) for visualization.")
#             return

#         # Just show graph
#         try:
#             mv.visualize_graph(args.place_name, args.network_type, output_html=args.output, open_in_browser=args.open, sample_edges=args.sample_edges)
#         except Exception as e:
#             print("Failed to visualize graph:", e)
#         return

#     # -- CORRIDORS (generate + combined HTML)
#     if args.corridors:
#         if not args.place_name or not args.network_type:
#             print("Provide --place_name (-n) and --network_type (-t) for corridor generation.")
#             return

#         # Resolve start/end coords: precedence explicit coords > place-name geocode
#         start_lat = args.start_lat
#         start_lon = args.start_lon
#         end_lat = args.end_lat
#         end_lon = args.end_lon

#         if (start_lat is None or start_lon is None) and args.start_place:
#             try:
#                 lat, lon = mg.geocode_place(args.start_place)
#                 start_lat = start_lat or lat
#                 start_lon = start_lon or lon
#                 print(f"Geocoded start_place '{args.start_place}' -> {start_lat}, {start_lon}")
#             except Exception as e:
#                 print(f"Failed to geocode start_place '{args.start_place}': {e}")
#                 return

#         if (end_lat is None or end_lon is None) and args.end_place:
#             try:
#                 lat, lon = mg.geocode_place(args.end_place)
#                 end_lat = end_lat or lat
#                 end_lon = end_lon or lon
#                 print(f"Geocoded end_place '{args.end_place}' -> {end_lat}, {end_lon}")
#             except Exception as e:
#                 print(f"Failed to geocode end_place '{args.end_place}': {e}")
#                 return

#         if not all(v is not None for v in [start_lat, start_lon, end_lat, end_lon]):
#             print("For --corridors, provide both start and end coordinates or place names that can be geocoded.")
#             return

#         # Load graph
#         try:
#             G = mv.load_graph_from_catalog(args.place_name, args.network_type)
#         except Exception as e:
#             print("Failed to load graph:", e)
#             return

#         # ensure travel_time present
#         mcorr.add_travel_time(G)

#         origin = (start_lat, start_lon)
#         dest = (end_lat, end_lon)
#         k = args.k_paths or 5
#         print(f"Generating up to {k} corridors between {origin} and {dest} ...")
#         corridors = mcorr.generate_k_corridors(G, origin, dest, k=k)
#         if not corridors:
#             print("No corridors found.")
#             return

#         # scoring weights
#         weights = {"travel_time": args.weight_time, "length": args.weight_length, "intersections": args.weight_intersections}
#         corridors_scored = mcorr.sort_and_score_corridors(corridors, scoring_weights=weights)

#         safe_place = _safe_name(args.place_name)
#         out_summary = f"mapdata/downloads/{safe_place}_corridors_summary.json"
#         mcorr.save_corridors_summary(corridors_scored, out_summary)
#         print(f"Saved corridors summary to {out_summary}")

#         # produce combined HTML showing all corridors (best highlighted)
#         out_html = f"mapdata/downloads/{safe_place}_corridors_all.html"
#         try:
#             mv.visualize_corridors(
#                 corridors_scored,
#                 G,
#                 place_name=args.place_name,
#                 network_type=args.network_type,
#                 output_html=out_html,
#                 open_in_browser=args.open,
#                 show_times=args.show_times,
#             )
#             print(f"Saved combined corridors map to {out_html}")
#             if args.open:
#                 webbrowser.open("file://" + os.path.abspath(out_html))
#         except Exception as e:
#             print("Failed to visualize corridors:", e)
#         return


# if __name__ == "__main__":
#     main()
























# # main.py
# """
# Quantimize CLI
# - list maps
# - download maps
# - visualize maps / compute single shortest path (--route)
# - generate corridors and visualize all corridors (--corridors)
# """
# import argparse
# import os
# import webbrowser

# import mapdata.down as md
# import mapdata.catalog as mc
# import mapdata.visualize as mv
# import mapdata.geocode as mg
# import mapdata.corridors as mcorr
# import mapdata.route as mr


# def build_parser():
#     parser = argparse.ArgumentParser(
#         description="Quantimize — download, visualize, and generate corridors on maps.",
#         epilog=(
#             "Example usage:\n"
#             "  python main.py --list\n"
#             "  python main.py -d -n 'Pune, India' -t drive\n"
#             "  python main.py --route -n 'Pune, India' -t drive --start_lat 18.5204 --start_lon 73.8567 --end_lat 18.5350 --end_lon 73.8630\n"
#             "  python main.py --corridors -n 'Pune, India' -t drive --start_place 'Wagholi, Pune' --end_place 'Pune Municipal Corporation, Pune' --k_paths 5\n"
#         )
#     )

#     # basic operations
#     parser.add_argument("-l", "--list", action="store_true", help="List all available maps.")
#     parser.add_argument("-d", "--download", action="store_true", help="Download the map data.")
#     parser.add_argument("-n", "--place_name", type=str, help="Name of the place to operate on (e.g., 'Pune, India').")
#     parser.add_argument("-t", "--network_type", type=str, help="Network type (e.g., 'drive', 'walk').")

#     # visualization & routing
#     parser.add_argument("--visualize", action="store_true", help="Create interactive HTML visualization of the map (graph only).")
#     parser.add_argument("--route", action="store_true", help="Compute fastest-by-time single route between start and end and save HTML.")
#     parser.add_argument("--output", type=str, help="Optional output HTML file path for visualization or route output.")
#     parser.add_argument("--sample_edges", type=int, help="If graph is huge, draw only first N edges (performance).")

#     # coordinates (explicit)
#     parser.add_argument("--start_lat", type=float, help="Start latitude for path visualization.")
#     parser.add_argument("--start_lon", type=float, help="Start longitude for path visualization.")
#     parser.add_argument("--end_lat", type=float, help="End latitude for path visualization.")
#     parser.add_argument("--end_lon", type=float, help="End longitude for path visualization.")

#     # geocode by place name
#     parser.add_argument("--start_place", type=str, help="Start place name (e.g., 'Wagholi, Pune').")
#     parser.add_argument("--end_place", type=str, help="End place name (e.g., 'Pune Municipal Corporation, Pune').")

#     # corridors / k-shortest (single integrated command)
#     parser.add_argument("--corridors", action="store_true", help="Generate k-shortest corridors between start and end and produce combined HTML showing all + best.")
#     parser.add_argument("--k_paths", type=int, help="Number of k-shortest paths to generate (default 5).")

#     # scoring weights for corridors (optional)
#     parser.add_argument("--weight_time", type=float, default=0.6, help="Weight for travel time in corridor scoring (default 0.6).")
#     parser.add_argument("--weight_length", type=float, default=0.2, help="Weight for length in corridor scoring (default 0.2).")
#     parser.add_argument("--weight_intersections", type=float, default=0.2, help="Weight for intersections in corridor scoring (default 0.2).")

#     # display options
#     parser.add_argument("--show_times", action="store_true", help="Show estimated travel time labels for each corridor on the combined map (in minutes).")
#     parser.add_argument("--open", action="store_true", help="Open the output HTML in the default browser after generation (default behavior for visualize/corridor).")

#     return parser


# def _safe_name(s: str) -> str:
#     return s.replace("/", "_").replace(",", "").replace(" ", "_")


# def main():
#     parser = build_parser()
#     args = parser.parse_args()

#     # -- LIST
#     if args.list:
#         mc.list_maps()

#     # -- DOWNLOAD
#     if args.download:
#         if not args.place_name or not args.network_type:
#             print("Please provide both --place_name (-n) and --network_type (-t) to download a map.")
#         else:
#             md.downmap(args.place_name, args.network_type)

#     # -- VISUALIZE (graph)
#     if args.visualize:
#         if not args.place_name or not args.network_type:
#             print("Provide --place_name (-n) and --network_type (-t) for visualization.")
#             return
#         try:
#             mv.visualize_graph(args.place_name, args.network_type, output_html=args.output, open_in_browser=args.open, sample_edges=args.sample_edges)
#         except Exception as e:
#             print("Failed to visualize graph:", e)
#         return

#     # Resolve start/end coords helper
#     def resolve_coords():
#         start_lat = args.start_lat
#         start_lon = args.start_lon
#         end_lat = args.end_lat
#         end_lon = args.end_lon

#         if (start_lat is None or start_lon is None) and args.start_place:
#             try:
#                 lat, lon = mg.geocode_place(args.start_place)
#                 start_lat = start_lat or lat
#                 start_lon = start_lon or lon
#                 print(f"Geocoded start_place '{args.start_place}' -> {start_lat}, {start_lon}")
#             except Exception as e:
#                 raise RuntimeError(f"Failed to geocode start_place '{args.start_place}': {e}")

#         if (end_lat is None or end_lon is None) and args.end_place:
#             try:
#                 lat, lon = mg.geocode_place(args.end_place)
#                 end_lat = end_lat or lat
#                 end_lon = end_lon or lon
#                 print(f"Geocoded end_place '{args.end_place}' -> {end_lat}, {end_lon}")
#             except Exception as e:
#                 raise RuntimeError(f"Failed to geocode end_place '{args.end_place}': {e}")

#         return start_lat, start_lon, end_lat, end_lon

#     # -- ROUTE (single best route)
#     if args.route:
#         if not args.place_name or not args.network_type:
#             print("Provide --place_name (-n) and --network_type (-t) for route generation.")
#             return
#         try:
#             start_lat, start_lon, end_lat, end_lon = resolve_coords()
#         except RuntimeError as e:
#             print(e)
#             return

#         if not all(v is not None for v in [start_lat, start_lon, end_lat, end_lon]):
#             print("For --route, provide both start and end coordinates or place names (that can be geocoded).")
#             return

#         try:
#             G = mv.load_graph_from_catalog(args.place_name, args.network_type)
#         except Exception as e:
#             print("Failed to load graph:", e)
#             return

#         origin = (start_lat, start_lon)
#         dest = (end_lat, end_lon)
#         out_html = args.output or f"mapdata/downloads/{_safe_name(args.place_name)}_route.html"
#         try:
#             outpath, _ = mr.compute_and_save_route(G, origin, dest, output_html=out_html, open_in_browser=args.open)
#             print(f"Saved route map to {outpath}")
#             if args.open:
#                 webbrowser.open("file://" + os.path.abspath(outpath))
#         except Exception as e:
#             print("Failed to compute or save route:", e)
#         return

#     # -- CORRIDORS (generate + combined HTML)
#     if args.corridors:
#         if not args.place_name or not args.network_type:
#             print("Provide --place_name (-n) and --network_type (-t) for corridor generation.")
#             return

#         try:
#             start_lat, start_lon, end_lat, end_lon = resolve_coords()
#         except RuntimeError as e:
#             print(e)
#             return

#         if not all(v is not None for v in [start_lat, start_lon, end_lat, end_lon]):
#             print("For --corridors, provide both start and end coordinates or place names that can be geocoded.")
#             return

#         try:
#             G = mv.load_graph_from_catalog(args.place_name, args.network_type)
#         except Exception as e:
#             print("Failed to load graph:", e)
#             return

#         mcorr.add_travel_time(G)
#         origin = (start_lat, start_lon)
#         dest = (end_lat, end_lon)
#         k = args.k_paths or 5
#         print(f"Generating up to {k} corridors between {origin} and {dest} ...")
#         corridors = mcorr.generate_k_corridors(G, origin, dest, k=k)
#         if not corridors:
#             print("No corridors found.")
#             return

#         weights = {"travel_time": args.weight_time, "length": args.weight_length, "intersections": args.weight_intersections}
#         corridors_scored = mcorr.sort_and_score_corridors(corridors, scoring_weights=weights)

#         safe_place = _safe_name(args.place_name)
#         out_summary = f"mapdata/downloads/{safe_place}_corridors_summary.json"
#         mcorr.save_corridors_summary(corridors_scored, out_summary)
#         print(f"Saved corridors summary to {out_summary}")

#         out_html = f"mapdata/downloads/{safe_place}_corridors_all.html"
#         try:
#             mv.visualize_corridors(
#                 corridors_scored,
#                 G,
#                 place_name=args.place_name,
#                 network_type=args.network_type,
#                 output_html=out_html,
#                 open_in_browser=args.open,
#                 show_times=args.show_times,
#             )
#             print(f"Saved combined corridors map to {out_html}")
#             if args.open:
#                 webbrowser.open("file://" + os.path.abspath(out_html))
#         except Exception as e:
#             print("Failed to visualize corridors:", e)
#         return


# if __name__ == "__main__":
#     main()

























# main.py
"""
Quantimize CLI (updated: supports corridor diversification via edge-penalization).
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
    parser = argparse.ArgumentParser(
        description="Quantimize — download, visualize, and generate corridors on maps.",
        epilog=(
            "Example usage:\n"
            "  python main.py --list\n"
            "  python main.py -d -n 'Pune, India' -t drive\n"
            "  python main.py --route -n 'Pune, India' -t drive --start_lat 18.5204 --start_lon 73.8567 --end_lat 18.5350 --end_lon 73.8630\n"
            "  python main.py --corridors -n 'Pune, India' -t drive --start_place 'Wagholi, Pune' --end_place 'Pune Municipal Corporation, Pune' --k_paths 5 --diversify --penalty 2.5\n"
        )
    )

    # basic operations
    parser.add_argument("-l", "--list", action="store_true", help="List all available maps.")
    parser.add_argument("-d", "--download", action="store_true", help="Download the map data.")
    parser.add_argument("-n", "--place_name", type=str, help="Name of the place to operate on (e.g., 'Pune, India').")
    parser.add_argument("-t", "--network_type", type=str, help="Network type (e.g., 'drive', 'walk').")

    # visualization & routing
    parser.add_argument("--visualize", action="store_true", help="Create interactive HTML visualization of the map (graph only).")
    parser.add_argument("--route", action="store_true", help="Compute fastest-by-time single route between start and end and save HTML.")
    parser.add_argument("--output", type=str, help="Optional output HTML file path for visualization or route output.")
    parser.add_argument("--sample_edges", type=int, help="If graph is huge, draw only first N edges (performance).")

    # coordinates (explicit)
    parser.add_argument("--start_lat", type=float, help="Start latitude for path visualization.")
    parser.add_argument("--start_lon", type=float, help="Start longitude for path visualization.")
    parser.add_argument("--end_lat", type=float, help="End latitude for path visualization.")
    parser.add_argument("--end_lon", type=float, help="End longitude for path visualization.")

    # geocode by place name
    parser.add_argument("--start_place", type=str, help="Start place name (e.g., 'Wagholi, Pune').")
    parser.add_argument("--end_place", type=str, help="End place name (e.g., 'Pune Municipal Corporation, Pune').")

    # corridors / k-shortest (single integrated command)
    parser.add_argument("--corridors", action="store_true", help="Generate k-shortest corridors between start and end and produce combined HTML showing all + best.")
    parser.add_argument("--k_paths", type=int, help="Number of k-shortest paths to generate (default 5).")

    # diversification and penalty
    parser.add_argument("--diversify", action="store_true", help="Use iterative edge penalization to produce diverse corridors.")
    parser.add_argument("--penalty", type=float, default=2.0, help="Penalty multiplicative factor to apply on edges of chosen path (default 2.0).")

    # scoring weights for corridors (optional)
    parser.add_argument("--weight_time", type=float, default=0.6, help="Weight for travel time in corridor scoring (default 0.6).")
    parser.add_argument("--weight_length", type=float, default=0.2, help="Weight for length in corridor scoring (default 0.2).")
    parser.add_argument("--weight_intersections", type=float, default=0.2, help="Weight for intersections in corridor scoring (default 0.2).")

    # display options
    parser.add_argument("--show_times", action="store_true", help="Show estimated travel time labels for each corridor on the combined map (in minutes).")
    parser.add_argument("--open", action="store_true", help="Open the output HTML in the default browser after generation (default behavior for visualize/corridor).")

    return parser


def _safe_name(s: str) -> str:
    return s.replace("/", "_").replace(",", "").replace(" ", "_")


def main():
    parser = build_parser()
    args = parser.parse_args()

    # -- LIST
    if args.list:
        mc.list_maps()

    # -- DOWNLOAD
    if args.download:
        if not args.place_name or not args.network_type:
            print("Please provide both --place_name (-n) and --network_type (-t) to download a map.")
        else:
            md.downmap(args.place_name, args.network_type)

    # -- VISUALIZE (graph)
    if args.visualize:
        if not args.place_name or not args.network_type:
            print("Provide --place_name (-n) and --network_type (-t) for visualization.")
            return
        try:
            mv.visualize_graph(args.place_name, args.network_type, output_html=args.output, open_in_browser=args.open, sample_edges=args.sample_edges)
        except Exception as e:
            print("Failed to visualize graph:", e)
        return

    # Resolve start/end coords helper
    def resolve_coords():
        start_lat = args.start_lat
        start_lon = args.start_lon
        end_lat = args.end_lat
        end_lon = args.end_lon

        if (start_lat is None or start_lon is None) and args.start_place:
            try:
                lat, lon = mg.geocode_place(args.start_place)
                start_lat = start_lat or lat
                start_lon = start_lon or lon
                print(f"Geocoded start_place '{args.start_place}' -> {start_lat}, {start_lon}")
            except Exception as e:
                raise RuntimeError(f"Failed to geocode start_place '{args.start_place}': {e}")

        if (end_lat is None or end_lon is None) and args.end_place:
            try:
                lat, lon = mg.geocode_place(args.end_place)
                end_lat = end_lat or lat
                end_lon = end_lon or lon
                print(f"Geocoded end_place '{args.end_place}' -> {end_lat}, {end_lon}")
            except Exception as e:
                raise RuntimeError(f"Failed to geocode end_place '{args.end_place}': {e}")

        return start_lat, start_lon, end_lat, end_lon

    # -- ROUTE (single best route)
    if args.route:
        if not args.place_name or not args.network_type:
            print("Provide --place_name (-n) and --network_type (-t) for route generation.")
            return
        try:
            start_lat, start_lon, end_lat, end_lon = resolve_coords()
        except RuntimeError as e:
            print(e)
            return

        if not all(v is not None for v in [start_lat, start_lon, end_lat, end_lon]):
            print("For --route, provide both start and end coordinates or place names (that can be geocoded).")
            return

        try:
            G = mv.load_graph_from_catalog(args.place_name, args.network_type)
        except Exception as e:
            print("Failed to load graph:", e)
            return

        origin = (start_lat, start_lon)
        dest = (end_lat, end_lon)
        out_html = args.output or f"mapdata/downloads/{_safe_name(args.place_name)}_route.html"
        try:
            outpath, _ = mr.compute_and_save_route(G, origin, dest, output_html=out_html, open_in_browser=args.open)
            print(f"Saved route map to {outpath}")
            if args.open:
                webbrowser.open("file://" + os.path.abspath(outpath))
        except Exception as e:
            print("Failed to compute or save route:", e)
        return

    # -- CORRIDORS (generate + combined HTML)
    if args.corridors:
        if not args.place_name or not args.network_type:
            print("Provide --place_name (-n) and --network_type (-t) for corridor generation.")
            return

        try:
            start_lat, start_lon, end_lat, end_lon = resolve_coords()
        except RuntimeError as e:
            print(e)
            return

        if not all(v is not None for v in [start_lat, start_lon, end_lat, end_lon]):
            print("For --corridors, provide both start and end coordinates or place names that can be geocoded.")
            return

        try:
            G = mv.load_graph_from_catalog(args.place_name, args.network_type)
        except Exception as e:
            print("Failed to load graph:", e)
            return

        mcorr.add_travel_time(G)
        origin = (start_lat, start_lon)
        dest = (end_lat, end_lon)
        k = args.k_paths or 5
        print(f"Generating up to {k} corridors between {origin} and {dest} ...")

        corridors = mcorr.generate_k_corridors(
            G,
            origin,
            dest,
            k=k,
            diversify=args.diversify,
            penalty_factor=args.penalty if args.penalty and args.penalty >= 1.0 else 2.0
        )

        if not corridors:
            print("No corridors found.")
            return

        weights = {"travel_time": args.weight_time, "length": args.weight_length, "intersections": args.weight_intersections}
        corridors_scored = mcorr.sort_and_score_corridors(corridors, scoring_weights=weights)

        safe_place = _safe_name(args.place_name)
        out_summary = f"mapdata/downloads/{safe_place}_corridors_summary.json"
        mcorr.save_corridors_summary(corridors_scored, out_summary)
        print(f"Saved corridors summary to {out_summary}")

        out_html = f"mapdata/downloads/{safe_place}_corridors_all.html"
        try:
            mv.visualize_corridors(
                corridors_scored,
                G,
                place_name=args.place_name,
                network_type=args.network_type,
                output_html=out_html,
                open_in_browser=args.open,
                show_times=args.show_times,
            )
            print(f"Saved combined corridors map to {out_html}")
            if args.open:
                webbrowser.open("file://" + os.path.abspath(out_html))
        except Exception as e:
            print("Failed to visualize corridors:", e)
        return


if __name__ == "__main__":
    main()
