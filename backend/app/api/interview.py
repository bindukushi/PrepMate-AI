"""Question generation and answer evaluation endpoints (login required)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.interview import Answer, InterviewSession, Question
from app.models.user import User
from app.schemas.interview import (
    EvaluateAnswerRequest,
    EvaluateAnswerResponse,
    GenerateQuestionRequest,
    GenerateQuestionResponse,
)
from app.services import catalog, interview_service
from app.services.llm_service import ModelUnavailableError, llm_service

router = APIRouter(tags=["Interview"])

MAX_FOLLOW_UP_LENGTH = 1000
MAX_LABEL_LENGTH = 190  # the database column holds 200 characters


def _model_label(use_adapter: bool) -> str:
    return llm_service.model_label(use_adapter)[:MAX_LABEL_LENGTH]


def _resolve_role_and_topic(role_id: str, topic_id: str):
    role = catalog.get_role(role_id)
    if role is None:
        raise HTTPException(status_code=400, detail=f"Unknown role: {role_id}")

    topic = catalog.get_topic(topic_id)
    if topic is None:
        raise HTTPException(status_code=400, detail=f"Unknown topic: {topic_id}")

    if role.id not in topic.role_ids:
        raise HTTPException(
            status_code=400,
            detail=f"Topic '{topic.id}' is not available for role '{role.id}'.",
        )
    return role, topic


@router.post("/generate-question", response_model=GenerateQuestionResponse)
def generate_question(
    payload: GenerateQuestionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GenerateQuestionResponse:
    role, topic = _resolve_role_and_topic(payload.role, payload.topic)

    interview_session = None
    if payload.session_id is not None:
        interview_session = db.get(InterviewSession, payload.session_id)
        if interview_session is None or interview_session.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Interview session not found.")
        if interview_session.role_id != role.id:
            raise HTTPException(status_code=400, detail="This session belongs to a different role.")

    # Release the database connection while the slow model runs.
    db.commit()

    try:
        question_text = interview_service.generate_question(
            role=role,
            topic=topic,
            difficulty=payload.difficulty,
            avoid_questions=payload.avoid_questions,
        )
    except ModelUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except interview_service.LLMOutputError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    question_label = _model_label(interview_service.QUESTION_USES_ADAPTER)
    question_fine_tuned = llm_service.uses_adapter(interview_service.QUESTION_USES_ADAPTER)

    if interview_session is None:
        interview_session = InterviewSession(user_id=current_user.id, role_id=role.id)
        db.add(interview_session)
        db.flush()

    question = Question(
        session_id=interview_session.id,
        user_id=current_user.id,
        topic_id=topic.id,
        difficulty=payload.difficulty,
        question_text=question_text,
        source="generated",
        llm_name=question_label,
    )
    db.add(question)
    db.commit()

    return GenerateQuestionResponse(
        question_id=question.id,
        session_id=interview_session.id,
        question=question_text,
        role=role.id,
        topic=topic.id,
        difficulty=payload.difficulty,
        llm_name=question_label,
        fine_tuned_active=question_fine_tuned,
    )


@router.post("/evaluate-answer", response_model=EvaluateAnswerResponse)
def evaluate_answer(
    payload: EvaluateAnswerRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EvaluateAnswerResponse:
    question = db.get(Question, payload.question_id)
    # Same 404 for "does not exist" and "belongs to someone else".
    if question is None or question.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Question not found.")

    role = catalog.get_role(question.session.role_id)
    topic = catalog.get_topic(question.topic_id)
    if role is None or topic is None:
        raise HTTPException(status_code=500, detail="This question uses a role or topic that no longer exists.")

    question_id = question.id
    session_id = question.session_id
    question_text = question.question_text
    difficulty = question.difficulty

    # Release the database connection while the slow model runs.
    db.commit()

    try:
        result = interview_service.evaluate_answer(
            role=role,
            topic=topic,
            question=question_text,
            answer=payload.answer,
        )
    except ModelUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except interview_service.LLMOutputError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    # Which model really produced this evaluation (the adapter is loaded by now, if enabled).
    answer_label = _model_label(interview_service.EVALUATION_USES_ADAPTER)
    answer_fine_tuned = llm_service.uses_adapter(interview_service.EVALUATION_USES_ADAPTER)

    answer = Answer(
        question_id=question_id,
        user_id=current_user.id,
        answer_text=payload.answer,
        score=result["score"],
        correct_points=result["correct_points"],
        missing_points=result["missing_points"],
        feedback=result["feedback"],
        improved_answer=result["improved_answer"],
        follow_up_question=result["follow_up_question"],
        llm_name=answer_label,
        fine_tuned_active=answer_fine_tuned,
    )
    db.add(answer)

    follow_up = None
    follow_up_text = result["follow_up_question"][:MAX_FOLLOW_UP_LENGTH]
    if len(follow_up_text) >= 5:
        follow_up = Question(
            session_id=session_id,
            user_id=current_user.id,
            topic_id=topic.id,
            difficulty=difficulty,
            question_text=follow_up_text,
            source="follow_up",
            parent_question_id=question_id,
            llm_name=answer_label,
        )
        db.add(follow_up)

    db.commit()

    return EvaluateAnswerResponse(
        **result,
        answer_id=answer.id,
        follow_up_question_id=follow_up.id if follow_up else None,
        llm_name=answer_label,
        fine_tuned_active=answer_fine_tuned,
    )