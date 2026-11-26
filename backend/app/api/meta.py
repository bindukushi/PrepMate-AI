"""Health, roles and topics endpoints."""

from dataclasses import asdict

from fastapi import APIRouter, HTTPException, Query

from app.core.config import get_settings
from app.schemas.meta import HealthResponse, RoleOut, TopicOut
from app.services import catalog
from app.services.llm_service import llm_service

router = APIRouter(tags=["Meta"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.app_env,
        llm_name=llm_service.model_name,
        llm_loaded=llm_service.is_loaded,
        fine_tuned_active=llm_service.fine_tuned_active,
        device=llm_service.device,
    )


@router.get("/roles", response_model=list[RoleOut])
def list_roles() -> list[dict]:
    return [asdict(role) for role in catalog.ROLES]


@router.get("/topics", response_model=list[TopicOut])
def list_topics(
    role: str | None = Query(default=None, description="Only show topics for this role id"),
) -> list[dict]:
    if role is None:
        topics = catalog.TOPICS
    else:
        if catalog.get_role(role) is None:
            raise HTTPException(status_code=404, detail=f"Unknown role: {role}")
        topics = catalog.topics_for_role(role)
    return [asdict(topic) for topic in topics]