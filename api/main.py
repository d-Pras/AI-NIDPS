from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, Optional
from src.inference import NIDPSInference
from src.siem import emit_alert
from src.soar import respond

app = FastAPI(title="AI-NIDPS API", version="1.0.0")
engine = None

class FlowRequest(BaseModel):
    features: Dict[str, float]
    source_ip: Optional[str] = None
    event_time: Optional[str] = None
    human_approved: bool = False

@app.on_event("startup")
def startup():
    global engine
    engine = NIDPSInference()

@app.get("/health")
def health():
    return {"status": "ok", "service": "AI-NIDPS"}

@app.post("/predict")
def predict(request: FlowRequest):
    try:
        result = engine.predict(request.features)
        alert = emit_alert(result, request.features, request.source_ip, request.event_time)
        soar = respond(alert, approved=request.human_approved)
        return {"inference": result, "alert": alert, "soar": soar}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
