# scripts/print_corridors.py
import json
import sys
p = "mapdata/downloads/Pune_India_corridors_summary.json"
try:
    d = json.load(open(p, "r", encoding="utf-8"))
except Exception as e:
    print("Failed to open", p, ":", e)
    sys.exit(1)

print(f"Loaded {len(d)} corridors from {p}\n")
for i, c in enumerate(d, start=1):
    stats = c.get("stats", {})
    mins = stats.get("total_travel_time_s", 0) / 60.0
    km = stats.get("total_length_m", 0) / 1000.0
    score = c.get("score", None)
    print(f"#{i}: {mins:.2f} min, {km:.2f} km, score={score:.3f}")
 