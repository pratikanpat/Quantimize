# backend/app.py
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session
import os, json, tempfile

from .db import SessionLocal, engine
from .models import Base, CorridorPlan, SignalAction
from .adapters import apply_csv_speeds_to_graph, apply_global_slowdown_graph, save_graph_copy, execute_signal_plan_mock, export_corridor_for_simulation
import mapdata.corridors as mcorr
import mapdata.visualize as mv

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Quantimize Backend (prototype)")

# Serve the frontend from the same origin so the browser can call the API without CORS headaches.
app.mount("/view", StaticFiles(directory="frontend", html=True), name="view")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# near your other pydantic models at top of file
from typing import Optional

class GenerateCorridorRequest(BaseModel):
    place: str
    network: str
    # Either provide start_lat/start_lon OR start_place
    start_lat: Optional[float] = None
    start_lon: Optional[float] = None
    start_place: Optional[str] = None
    # Either provide end_lat/end_lon OR end_place
    end_lat: Optional[float] = None
    end_lon: Optional[float] = None
    end_place: Optional[str] = None

    k: int = 5
    diversify: bool = False
    penalty: float = 2.0

    weight_time: float = 0.6
    weight_length: float = 0.2
    weight_intersections: float = 0.2

    show_times: bool = True


class CSVFeedResponse(BaseModel):
    graph_copy_path: str
    message: str

class SignalApplyRequest(BaseModel):
    plan_id: int
    intersections: list
    meta: dict = {}

class SimExportRequest(BaseModel):
    place: str
    network: str
    corridor_index: int = 0
    plan_id: int = None

@app.post("/feeds/csv")
async def upload_csv_and_apply(place: str, network: str, file: UploadFile = File(...)):
    try:
        temp_dir = tempfile.mkdtemp()
        csv_path = os.path.join(temp_dir, file.filename)
        contents = await file.read()
        with open(csv_path, "wb") as f:
            f.write(contents)
        G = apply_csv_speeds_to_graph(place, network, csv_path)
        out = save_graph_copy(G, place, network, suffix="from_csv")
        return {"graph_copy_path": out, "message": "Applied CSV speeds and saved graph copy."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/feeds/global_slowdown")
def create_global_scenario(place: str, network: str, slow_factor: float = 0.6):
    try:
        G = apply_global_slowdown_graph(place, network, slow_factor=slow_factor)
        out = save_graph_copy(G, place, network, suffix=f"slow_{int(slow_factor*100)}")
        return {"graph_copy_path": out, "message": f"Applied global slowdown {slow_factor} and saved graph copy."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@app.post("/corridors/generate")
def generate_corridors(req: GenerateCorridorRequest, db: Session = Depends(get_db)):
    """
    Generate corridors. Accepts either lat/lon or place names for origin/destination.
    Returns plan_id, html_url, and the corridors summary.
    """
    try:
        # Resolve start coordinates
        start_lat = req.start_lat
        start_lon = req.start_lon
        if (start_lat is None or start_lon is None):
            if req.start_place:
                import mapdata.geocode as mg
                lat, lon = mg.geocode_place(req.start_place)
                start_lat, start_lon = lat, lon
            else:
                raise HTTPException(status_code=400, detail="Provide start_lat/start_lon or start_place")

        # Resolve end coordinates
        end_lat = req.end_lat
        end_lon = req.end_lon
        if (end_lat is None or end_lon is None):
            if req.end_place:
                import mapdata.geocode as mg
                lat, lon = mg.geocode_place(req.end_place)
                end_lat, end_lon = lat, lon
            else:
                raise HTTPException(status_code=400, detail="Provide end_lat/end_lon or end_place")

        # Main corridor generation flow
        G = mv.load_graph_from_catalog(req.place, req.network)
        mcorr.add_travel_time(G)

        origin = (start_lat, start_lon)
        dest = (end_lat, end_lon)

        corridors = mcorr.generate_k_corridors(
            G, origin, dest, k=req.k, diversify=req.diversify, penalty_factor=req.penalty
        )

        weights = {
            "travel_time": req.weight_time,
            "length": req.weight_length,
            "intersections": req.weight_intersections
        }
        corridors_scored = mcorr.sort_and_score_corridors(corridors, scoring_weights=weights)

        # Save combined HTML into downloads and return a URL for frontend
        safe = req.place.replace(" ", "_").replace(",", "")
        filename = f"{safe}_corridors_all_api.html"
        html_path = f"mapdata/downloads/{filename}"
        mv.visualize_corridors(
            corridors_scored, G,
            place_name=req.place, network_type=req.network,
            output_html=html_path, open_in_browser=False, show_times=req.show_times
        )

        # persist plan
        plan = CorridorPlan(
            place=req.place,
            network=req.network,
            origin=f"{start_lat},{start_lon}",
            dest=f"{end_lat},{end_lon}",
            k=req.k,
            diversify=1 if req.diversify else 0,
            penalty=req.penalty,
            summary_json=json.dumps(corridors_scored)
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)

        html_url = f"/html/{filename}"
        return {"plan_id": plan.id, "html_url": html_url, "summary": corridors_scored}

    except HTTPException:
        # pass through known HTTPExceptions
        raise
    except Exception as e:
        # unexpected errors -> 500 with message
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/corridors/{plan_id}")
def get_corridor_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.query(CorridorPlan).filter(CorridorPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    return {"id": plan.id, "place": plan.place, "network": plan.network, "origin": plan.origin, "dest": plan.dest, "k": plan.k, "diversify": plan.diversify, "penalty": plan.penalty, "summary": json.loads(plan.summary_json), "created_at": plan.created_at.isoformat()}

@app.post("/signals/apply")
def apply_signals(req: SignalApplyRequest, db: Session = Depends(get_db)):
    plan = db.query(CorridorPlan).filter(CorridorPlan.id == req.plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    commands = execute_signal_plan_mock(req.intersections, req.meta)
    sa = SignalAction(plan_id=req.plan_id, description=f"Mock apply to {len(req.intersections)} intersections", status="executed")
    db.add(sa)
    db.commit()
    db.refresh(sa)
    return {"action_id": sa.id, "commands": commands}

@app.post("/simulate/export")
def export_for_simulation(req: SimExportRequest, db: Session = Depends(get_db)):
    if req.plan_id:
        plan = db.query(CorridorPlan).filter(CorridorPlan.id == req.plan_id).first()
        if not plan:
            raise HTTPException(status_code=404, detail="Plan not found")
        corridors = json.loads(plan.summary_json)
        if req.corridor_index >= len(corridors):
            raise HTTPException(status_code=400, detail="corridor_index out of range")
        corridor_obj = corridors[req.corridor_index]
        out_path = f"mapdata/downloads/{plan.place.replace(' ','_')}_corridor_{req.corridor_index+1}_plan.json"
        exported = export_corridor_for_simulation(plan.place, plan.network, corridor_obj, out_path)
        return {"exported_plan": exported}
    else:
        raise HTTPException(status_code=400, detail="Provide plan_id to export an existing corridor")

@app.get("/html/{filename:path}")
def serve_html(filename: str):
    path = os.path.join("mapdata", "downloads", filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path, media_type="text/html")
