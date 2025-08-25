# # main.py
# import argparse
# import mapdata.down as md
# import mapdata.catalog as mc
# import mapdata.visualize as mv
# import mapdata.geocode as mg  # new import
# import mapdata.corridors as mcorr # new one impor

# def build_parser():
#     parser = argparse.ArgumentParser(
#         description="Download map data and more functions coming soon.",
#         epilog="Example usage:\n"
#                "  python main.py --list\n"
#                "  python main.py -d -n 'Pune, India' -t drive\n"
#                "  python main.py --visualize -n 'Pune, India' -t drive --start_place 'Wagholi, Pune' --end_place 'Pune Municipal Corporation, Pune'\n"
#     )

#     parser.add_argument("-l", "--list", action="store_true", help="List all available maps.")
#     parser.add_argument("-d", "--download", action="store_true", help="Download the map data.")
#     parser.add_argument("-n", "--place_name", type=str, help="Name of the place to download the map for.")
#     parser.add_argument("-t", "--network_type", type=str, help="Type of network to download/visualize (e.g., 'drive', 'walk').")

#     parser.add_argument("--visualize", action="store_true", help="Create interactive HTML visualization of the map.")
#     parser.add_argument("--output", type=str, help="Optional output HTML file path for visualization.")
#     parser.add_argument("--sample_edges", type=int, help="If graph is huge, draw only first N edges (performance).")

#     # Coordinates (explicit)
#     parser.add_argument("--start_lat", type=float, help="Start latitude for path visualization.")
#     parser.add_argument("--start_lon", type=float, help="Start longitude for path visualization.")
#     parser.add_argument("--end_lat", type=float, help="End latitude for path visualization.")
#     parser.add_argument("--end_lon", type=float, help="End longitude for path visualization.")

#     # Place-name based geocoding (new)
#     parser.add_argument("--start_place", type=str, help="Start place name for geocoding (e.g., 'Wagholi, Pune').")
#     parser.add_argument("--end_place", type=str, help="End place name for geocoding (e.g., 'Pune Municipal Corporation, Pune').")

#     return parser

# def main():
#     parser = build_parser()
#     args = parser.parse_args()

#     # LIST maps
#     if args.list:
#         mc.list_maps()

#     # DOWNLOAD map
#     if args.download:
#         if not args.place_name or not args.network_type:
#             print("Please provide both --place_name (-n) and --network_type (-t) to download a map.")
#         else:
#             md.downmap(args.place_name, args.network_type)

#     # VISUALIZE map or visualize shortest path
#     if args.visualize:
#         if not args.place_name or not args.network_type:
#             print("Provide --place_name (-n) and --network_type (-t) for visualization.")
#             return

#         # Resolve start/end coordinates: precedence = direct coords > place-name geocode
#         start_lat = args.start_lat
#         start_lon = args.start_lon
#         end_lat = args.end_lat
#         end_lon = args.end_lon

#         # Use place-name geocoding if coords not provided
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

#         # If user provided full coordinates, compute path. If none, just visualize graph.
#         if all(v is not None for v in [start_lat, start_lon, end_lat, end_lon]):
#             mv.compute_and_visualize_shortest_path(
#                 args.place_name, args.network_type,
#                 start_lat, start_lon, end_lat, end_lon,
#                 output_html=args.output
#             )
#         else:
#             # no path coords provided — just visualize the whole graph
#             mv.visualize_graph(
#                 args.place_name, args.network_type,
#                 output_html=args.output,
#                 open_in_browser=True,
#                 sample_edges=args.sample_edges
#             )

# if __name__ == "__main__":
#     main()































# main.py
import argparse
import os
import webbrowser

import mapdata.down as md
import mapdata.catalog as mc
import mapdata.visualize as mv
import mapdata.geocode as mg
import mapdata.corridors as mcorr


def build_parser():
    parser = argparse.ArgumentParser(
        description="Quantimize — download, visualize, and generate corridors on maps.",
        epilog=(
            "Example usage:\n"
            "  python main.py --list\n"
            "  python main.py -d -n 'Pune, India' -t drive\n"
            "  python main.py --visualize -n 'Pune, India' -t drive --start_place 'Wagholi, Pune' "
            "--end_place 'Pune Municipal Corporation, Pune' --corridors --k_paths 5\n"
        )
    )

    # basic operations
    parser.add_argument("-l", "--list", action="store_true", help="List all available maps.")
    parser.add_argument("-d", "--download", action="store_true", help="Download the map data.")
    parser.add_argument("-n", "--place_name", type=str, help="Name of the place to operate on (e.g., 'Pune, India').")
    parser.add_argument("-t", "--network_type", type=str, help="Network type (e.g., 'drive', 'walk').")

    # visualization & routing
    parser.add_argument("--visualize", action="store_true", help="Create interactive HTML visualization of the map.")
    parser.add_argument("--output", type=str, help="Optional output HTML file path for visualization.")
    parser.add_argument("--sample_edges", type=int, help="If graph is huge, draw only first N edges (performance).")

    # coordinates (explicit)
    parser.add_argument("--start_lat", type=float, help="Start latitude for path visualization.")
    parser.add_argument("--start_lon", type=float, help="Start longitude for path visualization.")
    parser.add_argument("--end_lat", type=float, help="End latitude for path visualization.")
    parser.add_argument("--end_lon", type=float, help="End longitude for path visualization.")

    # geocode by place name
    parser.add_argument("--start_place", type=str, help="Start place name (e.g., 'Wagholi, Pune').")
    parser.add_argument("--end_place", type=str, help="End place name (e.g., 'Pune Municipal Corporation, Pune').")

    # corridors / k-shortest
    parser.add_argument("--corridors", action="store_true", help="Generate k-shortest corridors between start and end.")
    parser.add_argument("--k_paths", type=int, help="Number of k-shortest paths to generate (default 5).")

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

    # -- VISUALIZE / PATH / CORRIDORS
    if args.visualize:
        if not args.place_name or not args.network_type:
            print("Provide --place_name (-n) and --network_type (-t) for visualization.")
            return

        # Resolve start/end coords: precedence = explicit coords > place name geocode
        start_lat = args.start_lat
        start_lon = args.start_lon
        end_lat = args.end_lat
        end_lon = args.end_lon

        # Geocode if place names provided and coords are missing
        if (start_lat is None or start_lon is None) and args.start_place:
            try:
                lat, lon = mg.geocode_place(args.start_place)
                start_lat = start_lat or lat
                start_lon = start_lon or lon
                print(f"Geocoded start_place '{args.start_place}' -> {start_lat}, {start_lon}")
            except Exception as e:
                print(f"Failed to geocode start_place '{args.start_place}': {e}")
                return

        if (end_lat is None or end_lon is None) and args.end_place:
            try:
                lat, lon = mg.geocode_place(args.end_place)
                end_lat = end_lat or lat
                end_lon = end_lon or lon
                print(f"Geocoded end_place '{args.end_place}' -> {end_lat}, {end_lon}")
            except Exception as e:
                print(f"Failed to geocode end_place '{args.end_place}': {e}")
                return

        # If corridors requested, handle that and exit
        if args.corridors:
            # require both start & end coordinates resolved
            if not all(v is not None for v in [start_lat, start_lon, end_lat, end_lon]):
                print("For --corridors, provide both start and end coordinates or place names (that can be geocoded).")
                return

            # Load graph
            try:
                G = mv.load_graph_from_catalog(args.place_name, args.network_type)
            except Exception as e:
                print(f"Failed to load graph: {e}")
                return

            # ensure travel_time present
            mcorr.add_travel_time(G)

            origin = (start_lat, start_lon)
            dest = (end_lat, end_lon)
            k = args.k_paths or 5
            print(f"Generating up to {k} corridors between {origin} and {dest} ...")
            corridors = mcorr.generate_k_corridors(G, origin, dest, k=k)
            if not corridors:
                print("No corridors found.")
                return

            corridors_scored = mcorr.sort_and_score_corridors(corridors)
            safe_place = _safe_name(args.place_name)
            out_summary = f"mapdata/downloads/{safe_place}_corridors_summary.json"
            mcorr.save_corridors_summary(corridors_scored, out_summary)
            print(f"Saved corridors summary to {out_summary}")

            # create HTMLs for top 3 corridors (or fewer if not available)
            topN = min(3, len(corridors_scored))
            for i in range(topN):
                c = corridors_scored[i]
                html_path = f"mapdata/downloads/{safe_place}_corridor_{i+1}.html"
                mv.visualize_path_on_graph(G, c["nodes"], output_html=html_path, open_in_browser=False)
                print(f"Saved corridor #{i+1} map to {html_path}")

            # open corridor #1 automatically
            if topN > 0:
                webbrowser.open("file://" + os.path.abspath(f"mapdata/downloads/{safe_place}_corridor_1.html"))
            return

        # If start/end coords are present -> compute & visualize shortest path
        if all(v is not None for v in [start_lat, start_lon, end_lat, end_lon]):
            try:
                mv.compute_and_visualize_shortest_path(
                    args.place_name, args.network_type,
                    start_lat, start_lon, end_lat, end_lon,
                    output_html=args.output
                )
            except Exception as e:
                print(f"Failed to compute/visualize shortest path: {e}")
            return

        # Otherwise just visualize the graph
        try:
            mv.visualize_graph(
                args.place_name, args.network_type,
                output_html=args.output,
                open_in_browser=True,
                sample_edges=args.sample_edges
            )
        except Exception as e:
            print(f"Failed to visualize graph: {e}")


if __name__ == "__main__":
    main()
