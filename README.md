# **quantimize**

Prototype toolkit for **corridor routing experiments**.
Includes:

* A **FastAPI backend**
* A **CLI tool** for map downloading, routing, and corridor generation
* A **lightweight frontend** served directly by the backend

Ideal for experimenting with routing diversity, k-paths, corridor generation, and visualizing OSM networks.

---

## 📦 **Features**

* Download OpenStreetMap networks as **GraphML**
* Compute **single routes**
* Generate **k-diverse corridors** with optional penalties
* Visualize networks and routes in HTML
* FastAPI backend + static UI at `/ui`
* Automatic caching and artifact storage

---

## 🚀 **Quickstart (Windows PowerShell)**

```powershell
# 1) Clone / open the project
cd quantimize

# 2) Create & activate virtual environment (Python 3.11+ recommended)
python -m venv .venv
.\.venv\Scripts\Activate

# 3) Install dependencies (GeoPandas/OSMnx take a bit)
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4) Download a sample map (example: Pune driving network)
python main.py -d -n "Pune, India" -t drive

# 5) Start backend + UI (http://localhost:8000/ui)
uvicorn backend.app:app --reload --port 8000
```

Open **[http://localhost:8000/ui](http://localhost:8000/ui)** to use the in-browser interface.
Generated HTML/JSON artifacts go to `mapdata/downloads/`.

---

## 🧰 **CLI Cheatsheet**

```powershell
# List local cached maps
python main.py --list

# Download a map
python main.py -d -n "Pune, India" -t drive

# Visualize a saved map
python main.py --visualize -n "Pune, India" -t drive --open

# Compute a single route
python main.py --route -n "Pune, India" -t drive `
  --start_place "Wagholi, Pune" `
  --end_place "Pune Municipal Corporation, Pune" `
  --open

# Generate k-path corridor set
python main.py --corridors -n "Pune, India" -t drive `
  --start_place "Wagholi, Pune" `
  --end_place "Pune Municipal Corporation, Pune" `
  --k_paths 7 --diversify --penalty 2.0 --open
```

All outputs (maps, GraphML, corridor JSON, visuals) are stored under:

```
mapdata/downloads/
```

---

## 🗂️ **Project Structure**

```
quantimize/
│
├── backend/           # FastAPI backend
│   └── app.py
│
├── frontend/          # UI served at /ui
│
├── mapdata/
│   └── downloads/     # Saved maps, corridors, HTML routes
│
├── cache/             # Internal cached tiles/metadata
│
├── main.py            # CLI entrypoint
└── requirements.txt
```

---

## 📝 **Notes & Troubleshooting**

* First-time installation on Windows may require **Microsoft C++ Build Tools**, especially for GeoPandas and pyproj.
* If corridors are regenerated in the UI, new merged maps + JSON will appear under `mapdata/downloads/`.
* Works best on Python **3.11+**.

---
