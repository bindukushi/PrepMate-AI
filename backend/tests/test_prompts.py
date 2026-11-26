"""Checks that training and the app use the same prompt."""

from app.services import catalog, interview_service
from app.services.prompts import EVALUATION_SYSTEM_PROMPT, build_evaluation_messages

ROLE = catalog.get_role("python-developer")
TOPIC = catalog.get_topic("python")


def test_evaluation_messages_shape():
    messages = build_evaluation_messages(ROLE, TOPIC, "What is a list?", "A list is mutable.")
    assert [message["role"] for message in messages] == ["system", "user"]
    assert messages[0]["content"] == EVALUATION_SYSTEM_PROMPT
    assert "Role: Python Developer" in messages[1]["content"]
    assert "<answer>\nA list is mutable.\n</answer>" in messages[1]["content"]


def test_service_sends_exactly_the_training_prompt(monkeypatch):
    captured = {}

    def fake_generate(messages, max_new_tokens=300, temperature=0.7, use_adapter=True):
        captured["messages"] = messages
        return '{"score": 5, "feedback": "ok", "improved_answer": "better"}'

    monkeypatch.setattr(interview_service.llm_service, "generate", fake_generate)
    interview_service.evaluate_answer(ROLE, TOPIC, "What is a list?", "A list is mutable.")

    assert captured["messages"] == build_evaluation_messages(
        ROLE, TOPIC, "What is a list?", "A list is mutable."
    )