"""Checks the hand-written source data and builds train.jsonl, val.jsonl and test.jsonl.

Run from anywhere:   python training/scripts/build_dataset.py
"""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.services import catalog  # noqa: E402
from app.services.prompts import build_evaluation_messages  # noqa: E402

SOURCE_DIR = ROOT / "training" / "data" / "source"
OUTPUT_DIR = ROOT / "training" / "data"

SPLITS = ("train", "val", "test")
DIFFICULTIES = ("easy", "medium", "hard")

# The allowed score range for each type of candidate answer.
SCORE_BANDS = {
    "strong": (9, 10),
    "strong_paraphrase": (8, 10),
    "partial": (5, 6),
    "weak": (3, 4),
    "incorrect": (0, 2),
}
STRONG_QUALITIES = ("strong", "strong_paraphrase")

# The model writes its reasoning first and the score after it.
TARGET_KEY_ORDER = (
    "correct_points",
    "missing_points",
    "feedback",
    "score",
    "improved_answer",
    "follow_up_question",
)

ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]*$")
MAX_COMPLETION_CHARS = 3500
REQUIRED_QUESTION_FIELDS = (
    "id",
    "role",
    "topic",
    "difficulty",
    "split",
    "question",
    "key_points",
    "reference_answer",
    "follow_up_question",
    "answers",
)


def load_source_questions(source_dir: Path = SOURCE_DIR) -> list[dict]:
    files = sorted(source_dir.glob("*.json"))
    if not files:
        raise SystemExit(f"No .json source files found in {source_dir}")

    questions: list[dict] = []
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as error:
            raise SystemExit(
                f"{path.name}: invalid JSON at line {error.lineno}, column {error.colno}: {error.msg}"
            ) from error
        if not isinstance(data, list):
            raise SystemExit(f"{path.name}: the file must contain a JSON list of questions.")
        for item in data:
            if not isinstance(item, dict):
                raise SystemExit(f"{path.name}: every item in the list must be an object.")
            item["_file"] = path.name
            questions.append(item)
    return questions


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _is_text(value, min_length=1, max_length=5000) -> bool:
    return isinstance(value, str) and min_length <= len(value.strip()) <= max_length


def _is_text_list(value) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and item.strip() for item in value)


def make_target(question: dict, answer: dict) -> dict:
    values = {
        "correct_points": answer["correct_points"],
        "missing_points": answer["missing_points"],
        "feedback": answer["feedback"].strip(),
        "score": answer["score"],
        "improved_answer": question["reference_answer"].strip(),
        "follow_up_question": question["follow_up_question"].strip(),
    }
    return {key: values[key] for key in TARGET_KEY_ORDER}


def validate(questions: list[dict]) -> list[str]:
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_questions: dict[str, str] = {}
    seen_answers: dict[str, str] = {}
    questions_per_split: Counter = Counter()

    for q in questions:
        where = f"{q.get('_file', '?')} / {q.get('id', '<missing id>')}"

        def fail(message: str, where: str = where) -> None:
            errors.append(f"{where}: {message}")

        missing = [field for field in REQUIRED_QUESTION_FIELDS if field not in q]
        if missing:
            fail(f"missing fields: {', '.join(missing)}")
            continue

        if not isinstance(q["id"], str) or not ID_PATTERN.match(q["id"]):
            fail("id must use only lowercase letters, digits and hyphens")
        elif q["id"] in seen_ids:
            fail(f"duplicate id (also used in {seen_ids[q['id']]})")
        else:
            seen_ids[q["id"]] = q["_file"]

        if catalog.get_role(q["role"]) is None:
            fail(f"unknown role '{q['role']}'")
        topic = catalog.get_topic(q["topic"])
        if topic is None:
            fail(f"unknown topic '{q['topic']}'")
        elif q["role"] not in topic.role_ids:
            fail(f"topic '{q['topic']}' is not available for role '{q['role']}'")

        if q["difficulty"] not in DIFFICULTIES:
            fail(f"difficulty must be one of {DIFFICULTIES}")
        if q["split"] not in SPLITS:
            fail(f"split must be one of {SPLITS}")
        else:
            questions_per_split[q["split"]] += 1

        if not _is_text(q["question"], 10, 1000):
            fail("question must be text of 10 to 1000 characters")
        else:
            key = _normalize(q["question"])
            if key in seen_questions:
                fail(f"same question text as {seen_questions[key]}")
            seen_questions[key] = q["id"]
        if not _is_text(q["reference_answer"], 20, 3000):
            fail("reference_answer must be text of 20 to 3000 characters")
        if not _is_text(q["follow_up_question"], 5, 1000):
            fail("follow_up_question must be text of 5 to 1000 characters")
        if not _is_text_list(q["key_points"]) or not q["key_points"]:
            fail("key_points must be a non-empty list of text")

        if not isinstance(q["answers"], list) or not q["answers"]:
            fail("answers must be a non-empty list")
            continue

        qualities_present = set()
        for index, answer in enumerate(q["answers"], start=1):
            label = f"answer {index}"
            if not isinstance(answer, dict):
                fail(f"{label}: must be an object")
                continue

            quality = answer.get("quality")
            if quality not in SCORE_BANDS:
                fail(f"{label}: quality must be one of {tuple(SCORE_BANDS)}")
                continue
            qualities_present.add(quality)
            label = f"answer {index} ({quality})"

            problems = []
            if not _is_text(answer.get("text"), 1, 5000):
                problems.append("text must be 1 to 5000 characters")
            score = answer.get("score")
            low, high = SCORE_BANDS[quality]
            if not isinstance(score, int) or isinstance(score, bool) or not low <= score <= high:
                problems.append(f"score must be a whole number from {low} to {high}")
            if not _is_text_list(answer.get("correct_points")):
                problems.append("correct_points must be a list of text (it may be empty)")
            if not _is_text_list(answer.get("missing_points")):
                problems.append("missing_points must be a list of text (it may be empty)")
            if not _is_text(answer.get("feedback"), 10, 1500):
                problems.append("feedback must be text of 10 to 1500 characters")

            if problems:
                for problem in problems:
                    fail(f"{label}: {problem}")
                continue

            if quality in STRONG_QUALITIES and not answer["correct_points"]:
                fail(f"{label}: a strong answer needs at least one correct point")
            if quality in ("partial", "weak", "incorrect") and not answer["missing_points"]:
                fail(f"{label}: this answer type needs at least one missing point")

            key = _normalize(answer["text"])
            if key in seen_answers:
                fail(f"{label}: same answer text as {seen_answers[key]}")
            seen_answers[key] = f"{q['id']} {label}"

            if len(json.dumps(make_target(q, answer), ensure_ascii=False)) > MAX_COMPLETION_CHARS:
                fail(f"{label}: the training target is too long (over {MAX_COMPLETION_CHARS} characters)")

        missing_qualities = set(SCORE_BANDS) - qualities_present
        if missing_qualities:
            fail(f"needs at least one answer of each type; missing: {sorted(missing_qualities)}")

    for split in SPLITS:
        if questions_per_split[split] == 0:
            errors.append(f"no questions are assigned to the '{split}' split")

    return errors


def build_records(questions: list[dict]) -> list[dict]:
    records = []
    for q in sorted(questions, key=lambda item: item["id"]):
        role = catalog.get_role(q["role"])
        topic = catalog.get_topic(q["topic"])
        for number, answer in enumerate(q["answers"], start=1):
            prompt = build_evaluation_messages(
                role, topic, q["question"].strip(), answer["text"].strip()
            )
            target = make_target(q, answer)
            records.append(
                {
                    "id": f"{q['id']}-{answer['quality']}-{number}",
                    "prompt": prompt,
                    "completion": [
                        {"role": "assistant", "content": json.dumps(target, ensure_ascii=False)}
                    ],
                    "meta": {
                        "question_id": q["id"],
                        "split": q["split"],
                        "role": q["role"],
                        "topic": q["topic"],
                        "difficulty": q["difficulty"],
                        "quality": answer["quality"],
                        "score": answer["score"],
                        "criteria": q["key_points"],
                        "reference_answer": q["reference_answer"].strip(),
                    },
                }
            )
    return records


def _write_jsonl(path: Path, records: list[dict]) -> str:
    text = "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records)
    path.write_text(text, encoding="utf-8", newline="\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    questions = load_source_questions()
    errors = validate(questions)
    if errors:
        print(f"Found {len(errors)} problem(s) in the source data:\n")
        for error in errors:
            print(f" - {error}")
        print("\nNothing was written. Fix the problems and run the script again.")
        return 1

    records = build_records(questions)
    card = {
        "origin": (
            "Hand-written seed examples. Scores and feedback are the author's judgement "
            "against the scoring guide in backend/app/services/prompts.py."
        ),
        "format": (
            "Conversational prompt-completion JSONL: prompt = [system, user], "
            "completion = [assistant JSON]. meta holds the evaluation criteria and is not used for training."
        ),
        "source_files": sorted({q["_file"] for q in questions}),
        "files": {},
        "by_topic": {},
        "by_quality": {},
        "score_counts": {},
    }

    print("Dataset built.\n")
    for split in SPLITS:
        subset = [record for record in records if record["meta"]["split"] == split]
        path = OUTPUT_DIR / f"{split}.jsonl"
        digest = _write_jsonl(path, subset)
        question_ids = {record["meta"]["question_id"] for record in subset}

        card["files"][split] = {
            "path": f"training/data/{split}.jsonl",
            "examples": len(subset),
            "questions": len(question_ids),
            "sha256": digest,
        }
        card["by_topic"][split] = dict(sorted(Counter(r["meta"]["topic"] for r in subset).items()))
        card["by_quality"][split] = dict(sorted(Counter(r["meta"]["quality"] for r in subset).items()))
        print(f"  {split:<6} {len(subset):>3} examples from {len(question_ids)} questions  -> {path.name}")

    card["score_counts"] = dict(
        sorted(Counter(str(r["meta"]["score"]) for r in records).items(), key=lambda kv: int(kv[0]))
    )

    (OUTPUT_DIR / "dataset_card.json").write_text(
        json.dumps(card, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print("\nScore counts:", card["score_counts"])
    print("A summary was written to training/data/dataset_card.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())