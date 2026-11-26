"""Tests for the fine-tuned adapter settings, checks and honest reporting (no model download)."""

import json

import pytest

from app.api import meta
from app.core.config import Settings
from app.services import interview_service
from app.services.llm_service import LLMService, ModelUnavailableError, inspect_adapter

BASE = "Qwen/Qwen2.5-1.5B-Instruct"


def make_settings(**overrides):
    values = {"base_model_name": BASE, "use_fine_tuned_model": False, "adapter_path": ""}
    values.update(overrides)
    return Settings(**values)


def make_adapter(folder, base=BASE):
    folder.mkdir(parents=True)
    (folder / "adapter_config.json").write_text(
        json.dumps({"base_model_name_or_path": base}), encoding="utf-8"
    )
    (folder / "adapter_model.safetensors").write_bytes(b"x")
    return folder


def test_adapter_is_disabled_by_default():
    check = inspect_adapter(make_settings())
    assert check.requested is False
    assert check.status == "disabled"


def test_adapter_requested_without_a_path():
    assert inspect_adapter(make_settings(use_fine_tuned_model=True)).status == "not_configured"


def test_adapter_folder_missing(tmp_path):
    settings = make_settings(use_fine_tuned_model=True, adapter_path=str(tmp_path / "nope"))
    assert inspect_adapter(settings).status == "missing"


def test_adapter_folder_incomplete(tmp_path):
    folder = tmp_path / "adapter"
    folder.mkdir()
    settings = make_settings(use_fine_tuned_model=True, adapter_path=str(folder))
    assert inspect_adapter(settings).status == "incomplete"


def test_adapter_trained_on_a_different_base_model(tmp_path):
    folder = make_adapter(tmp_path / "adapter", base="some/other-model")
    settings = make_settings(use_fine_tuned_model=True, adapter_path=str(folder))
    check = inspect_adapter(settings)
    assert check.status == "mismatch"
    assert "some/other-model" in check.message


def test_adapter_ready(tmp_path):
    folder = make_adapter(tmp_path / "adapter")
    settings = make_settings(use_fine_tuned_model=True, adapter_path=str(folder))
    check = inspect_adapter(settings)
    assert check.status == "ready"
    assert check.directory == folder


def test_service_refuses_to_start_with_an_unusable_adapter(tmp_path):
    service = LLMService(
        make_settings(use_fine_tuned_model=True, adapter_path=str(tmp_path / "nope"))
    )
    with pytest.raises(ModelUnavailableError) as error:
        service.load()

    assert "USE_FINE_TUNED_MODEL" in str(error.value)
    assert service.is_loaded is False
    assert service.fine_tuned_active is False
    assert service.adapter_status == "missing"


def test_labels_are_honest_about_the_adapter():
    service = LLMService(make_settings())
    assert service.model_label(True) == BASE
    assert service.uses_adapter(True) is False

    service._adapter_loaded = True  # pretend the adapter is loaded
    service._adapter_name = "run-1"
    assert service.model_label(True) == f"{BASE} + LoRA adapter (run-1)"
    assert service.model_label(False) == BASE
    assert service.uses_adapter(True) is True
    assert service.uses_adapter(False) is False
    assert service.adapter_status == "active"


def test_health_reports_an_adapter_problem(client, monkeypatch, tmp_path):
    service = LLMService(
        make_settings(use_fine_tuned_model=True, adapter_path=str(tmp_path / "nope"))
    )
    monkeypatch.setattr(meta, "llm_service", service)

    body = client.get("/health").json()
    assert body["fine_tuned_requested"] is True
    assert body["fine_tuned_active"] is False
    assert body["adapter_status"] == "missing"


def test_questions_use_the_base_model_and_evaluations_use_the_adapter(
    client, auth_headers, monkeypatch
):
    seen = []
    evaluation_reply = json.dumps(
        {
            "score": 7,
            "correct_points": ["a"],
            "missing_points": ["b"],
            "feedback": "Feedback.",
            "improved_answer": "Better.",
            "follow_up_question": "Why does that matter?",
        }
    )

    def fake_generate(messages, max_new_tokens=300, temperature=0.7, use_adapter=True):
        seen.append(use_adapter)
        return "What is a list in Python?" if len(seen) == 1 else evaluation_reply

    monkeypatch.setattr(interview_service.llm_service, "generate", fake_generate)

    question = client.post(
        "/generate-question",
        json={"role": "python-developer", "topic": "python"},
        headers=auth_headers,
    ).json()
    response = client.post(
        "/evaluate-answer",
        json={"question_id": question["question_id"], "answer": "A list is mutable."},
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    assert seen == [False, True]