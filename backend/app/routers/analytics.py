from fastapi import APIRouter, HTTPException

from ..db import db_session, row_to_dict
from ..services.analytics_service import compute_event_analytics
from ..services.verify_service import compute_readiness_and_missing

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.post("/{event_id}/compute")
def recompute_analytics(event_id: str):
    with db_session() as conn:
        if not conn.execute("SELECT id FROM events WHERE id = ?", (event_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Event not found")
    analytics = compute_event_analytics(event_id)
    readiness = compute_readiness_and_missing(event_id)
    return {"analytics": analytics, "readiness": readiness}


@router.get("/{event_id}")
def get_analytics(event_id: str):
    with db_session() as conn:
        ev = row_to_dict(conn.execute("SELECT id, analytics_json FROM events WHERE id = ?", (event_id,)).fetchone())
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    return {"analytics": compute_event_analytics(event_id)}
