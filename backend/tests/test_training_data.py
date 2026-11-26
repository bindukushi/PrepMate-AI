"""Checks the training dataset source files and the build script."""

import importlib.util
import json
from pathlib import Path

from app.services.prompts import EVALUATION_SYSTEM_PROMPT

SCRIPT = Path(__file__).resolve().parents[2] / "training" / "scripts" / "build_dataset.py"


def load_build_module():
    spec = importlib.util.spec_from_file_location("build_dataset", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_source_data_is_valid():
    module = load_build_module()
    assert module.validate(module.load_source_questions()) == []


def test_splits_do_not_share_questions():
    module = load_build_module()
    records = module.build_records(module.load_source_questions())

    by_split = {}
    for record in records:
        by_split.setdefault(record["meta"]["split"], set()).add(record["meta"]["question_id"])

    assert set(by_split) == {"train", "val", "test"}
    assert by_split["train"].isdisjoint(by_split["val"])
    assert by_split["train"].isdisjoint(by_split["test"])
    assert by_split["val"].isdisjoint(by_split["test"])


def test_records_match_the_app_prompt_and_output_format():
    module = load_build_module()
    records = module.build_records(module.load_source_questions())
    assert records

    for record in records:
        system, user = record["prompt"]
        assert system["role"] == "system"
        assert system["content"] == EVALUATION_SYSTEM_PROMPT
        assert user["role"] == "user"
        assert "<answer>" in user["content"]

        assert len(record["completion"]) == 1
        assert record["completion"][0]["role"] == "assistant"
        target = json.loads(record["completion"][0]["content"])
        assert tuple(target) == module.TARGET_KEY_ORDER
        assert 0 <= target["score"] <= 10