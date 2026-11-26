"""Schemas for the history and progress endpoints."""

from datetime import datetime

from pydantic import BaseModel


class HistoryItem(BaseModel):
    answer_id: int
    session_id: int
    question_id: int
    created_at: datetime
    role_id: str
    topic_id: str
    topic_name: str
    difficulty: str
    question: str
    answer: str
    score: float
    correct_points: list[str]
    missing_points: list[str]
    feedback: str
    improved_answer: str
    follow_up_question: str
    llm_name: str
    fine_tuned_active: bool


class HistoryResponse(BaseModel):
    items: list[HistoryItem]
    total: int
    limit: int
    offset: int


class TopicStat(BaseModel):
    topic_id: str
    name: str
    count: int
    average: float


class TrendPoint(BaseModel):
    answer_id: int
    created_at: datetime
    score: float
    topic_id: str
    topic_name: str


class ProgressResponse(BaseModel):
    total_answers: int
    sessions_count: int
    average_score: float | None
    strongest_topic: TopicStat | None
    weakest_topic: TopicStat | None
    topics: list[TopicStat]
    trend: list[TrendPoint]  # oldest first, last 30 answers