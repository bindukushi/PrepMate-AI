"""Schemas for question generation and answer evaluation."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class GenerateQuestionRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    role: str = Field(min_length=1, max_length=50, examples=["python-developer"])
    topic: str = Field(min_length=1, max_length=50, examples=["python"])
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    avoid_questions: list[str] = Field(
        default_factory=list,
        max_length=10,
        description="Earlier questions the model should not repeat.",
    )
    session_id: int | None = Field(
        default=None,
        ge=1,
        description="Add the question to this session. Leave empty to start a new session.",
    )


class GenerateQuestionResponse(BaseModel):
    question_id: int
    session_id: int
    question: str
    role: str
    topic: str
    difficulty: str
    llm_name: str
    fine_tuned_active: bool


class EvaluateAnswerRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question_id: int = Field(ge=1)
    answer: str = Field(min_length=1, max_length=5000)


class EvaluateAnswerResponse(BaseModel):
    answer_id: int
    score: float = Field(ge=0, le=10)
    correct_points: list[str]
    missing_points: list[str]
    feedback: str
    improved_answer: str
    follow_up_question: str
    follow_up_question_id: int | None
    llm_name: str
    fine_tuned_active: bool