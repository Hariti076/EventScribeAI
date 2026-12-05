from fastapi import APIRouter

from ..services.template_service import list_templates, recommend_templates_for_event

router = APIRouter(prefix="/api/templates", tags=["templates"])


@router.get("")
def get_all_templates():
    return {"templates": list_templates()}


@router.get("/recommend/{event_id}")
def get_recommended_templates(event_id: str):
    return {"templates": recommend_templates_for_event(event_id)}
