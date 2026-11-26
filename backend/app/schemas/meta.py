"""Schemas for the health, roles and topics endpoints."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    llm_name: str
    llm_loaded: bool
    fine_tuned_active: bool
    device: str | None


class RoleOut(BaseModel):
    id: str
    name: str
    description: str


class TopicOut(BaseModel):
    id: str
    name: str
    description: str
    role_ids: list[str]