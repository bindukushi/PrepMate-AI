"""Saved interview history and progress statistics."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.base import as_utc
from app.db.session import get_db
from app.models.interview import Answer, InterviewSession, Question
from app.models.user import User
from app.schemas.history import (
    HistoryItem,
    HistoryResponse,
    ProgressResponse,
    TopicStat,
    TrendPoint,
)
from app.services import catalog

router = APIRouter(tags=["History"])

TREND_POINTS = 30


def _topic_name(topic_id: str) -> str:
    topic = catalog.get_topic(topic_id)
    return topic.name if topic else topic_id


@router.get("/history", response_model=HistoryResponse)
def get_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HistoryResponse:
    rows = db.execute(
        select(Answer, Question, InterviewSession.role_id)
        .join(Question, Answer.question_id == Question.id)
        .join(InterviewSession, Question.session_id == InterviewSession.id)
        .where(Answer.user_id == current_user.id)
        .order_by(Answer.created_at.desc(), Answer.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    total = db.scalar(select(func.count(Answer.id)).where(Answer.user_id == current_user.id)) or 0

    items = [
        HistoryItem(
            answer_id=answer.id,
            session_id=question.session_id,
            question_id=question.id,
            created_at=as_utc(answer.created_at),
            role_id=role_id,
            topic_id=question.topic_id,
            topic_name=_topic_name(question.topic_id),
            difficulty=question.difficulty,
            question=question.question_text,
            answer=answer.answer_text,
            score=answer.score,
            correct_points=answer.correct_points or [],
            missing_points=answer.missing_points or [],
            feedback=answer.feedback,
            improved_answer=answer.improved_answer,
            follow_up_question=answer.follow_up_question or "",
            llm_name=answer.llm_name,
            fine_tuned_active=answer.fine_tuned_active,
        )
        for answer, question, role_id in rows
    ]
    return HistoryResponse(items=items, total=total, limit=limit, offset=offset)


@router.get("/progress", response_model=ProgressResponse)
def get_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProgressResponse:
    user_id = current_user.id

    total, average = db.execute(
        select(func.count(Answer.id), func.avg(Answer.score)).where(Answer.user_id == user_id)
    ).one()

    sessions_count = (
        db.scalar(
            select(func.count(func.distinct(Question.session_id)))
            .select_from(Answer)
            .join(Question, Answer.question_id == Question.id)
            .where(Answer.user_id == user_id)
        )
        or 0
    )

    topic_rows = db.execute(
        select(Question.topic_id, func.count(Answer.id), func.avg(Answer.score))
        .select_from(Answer)
        .join(Question, Answer.question_id == Question.id)
        .where(Answer.user_id == user_id)
        .group_by(Question.topic_id)
    ).all()

    topics = sorted(
        (
            TopicStat(
                topic_id=topic_id,
                name=_topic_name(topic_id),
                count=count,
                average=round(float(topic_average), 2),
            )
            for topic_id, count, topic_average in topic_rows
        ),
        key=lambda stat: (-stat.average, stat.name),
    )

    trend_rows = db.execute(
        select(Answer.id, Answer.created_at, Answer.score, Question.topic_id)
        .select_from(Answer)
        .join(Question, Answer.question_id == Question.id)
        .where(Answer.user_id == user_id)
        .order_by(Answer.created_at.desc(), Answer.id.desc())
        .limit(TREND_POINTS)
    ).all()

    trend = [
        TrendPoint(
            answer_id=answer_id,
            created_at=as_utc(created_at),
            score=score,
            topic_id=topic_id,
            topic_name=_topic_name(topic_id),
        )
        for answer_id, created_at, score, topic_id in reversed(trend_rows)
    ]

    return ProgressResponse(
        total_answers=total,
        sessions_count=sessions_count,
        average_score=round(float(average), 2) if total else None,
        strongest_topic=topics[0] if topics else None,
        weakest_topic=topics[-1] if len(topics) > 1 else None,
        topics=topics,
        trend=trend,
    )