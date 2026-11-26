"""Runs the model for the interview features and turns its replies into clean data."""

import json
import re

from app.services.catalog import Role, Topic
from app.services.llm_service import llm_service
from app.services.prompts import build_evaluation_messages, build_question_messages

MAX_EVALUATION_ATTEMPTS = 2

# The adapter was trained on answer evaluation only, so questions use the plain base model.
QUESTION_USES_ADAPTER = False
EVALUATION_USES_ADAPTER = True


class LLMOutputError(ValueError):
    """Raised when the model's reply cannot be turned into valid data."""


def _clean_question(raw: str) -> str:
    text = raw.strip().split("\n\n")[0].strip().strip("\"'").strip()
    text = re.sub(r"^(question\s*\d*\s*[:.\-]\s*)", "", text, flags=re.IGNORECASE)
    text = text.strip().strip("\"'").strip()
    if not text:
        raise LLMOutputError("The model returned an empty question.")
    return text


def generate_question(
    role: Role,
    topic: Topic,
    difficulty: str,
    avoid_questions: list[str],
) -> str:
    raw = llm_service.generate(
        messages=build_question_messages(role, topic, difficulty, avoid_questions),
        max_new_tokens=120,
        temperature=0.8,
        use_adapter=QUESTION_USES_ADAPTER,
    )
    return _clean_question(raw)


def extract_json(text: str) -> dict:
    """Find the first valid JSON object inside the model's reply."""
    cleaned = text.replace("```json", "").replace("```", "")
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", cleaned):
        try:
            data, _ = decoder.raw_decode(cleaned[match.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            return data
    raise LLMOutputError("The model did not return valid JSON.")


def _to_string_list(value) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    items = [str(item).strip() for item in value if str(item).strip()]
    return items[:6]


def _to_score(value) -> float:
    match = re.search(r"\d+(\.\d+)?", str(value))
    if match is None:
        raise LLMOutputError("The model did not return a numeric score.")
    return round(min(max(float(match.group()), 0.0), 10.0), 1)


def _normalize_evaluation(data: dict) -> dict:
    feedback = str(data.get("feedback", "")).strip()
    improved_answer = str(data.get("improved_answer", "")).strip()
    if not feedback or not improved_answer or "score" not in data:
        raise LLMOutputError("The model reply is missing required fields.")

    return {
        "score": _to_score(data["score"]),
        "correct_points": _to_string_list(data.get("correct_points", [])),
        "missing_points": _to_string_list(data.get("missing_points", [])),
        "feedback": feedback,
        "improved_answer": improved_answer,
        "follow_up_question": str(data.get("follow_up_question", "")).strip(),
    }


def evaluate_answer(role: Role, topic: Topic, question: str, answer: str) -> dict:
    messages = build_evaluation_messages(role, topic, question, answer)

    last_error: LLMOutputError | None = None
    for attempt in range(MAX_EVALUATION_ATTEMPTS):
        raw = llm_service.generate(
            messages=messages,
            max_new_tokens=700,
            temperature=0.2 if attempt == 0 else 0.0,
            use_adapter=EVALUATION_USES_ADAPTER,
        )
        try:
            return _normalize_evaluation(extract_json(raw))
        except LLMOutputError as error:
            last_error = error

    raise LLMOutputError(
        f"The model could not produce a valid evaluation after {MAX_EVALUATION_ATTEMPTS} tries: {last_error}"
    )