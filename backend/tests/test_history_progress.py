"""Tests for /history and /progress."""

import json


def eval_reply(score):
    return json.dumps(
        {
            "score": score,
            "correct_points": ["good"],
            "missing_points": ["more detail"],
            "feedback": "Feedback text.",
            "improved_answer": "Improved answer.",
            "follow_up_question": "Why does that matter?",
        }
    )


def ask_and_answer(client, headers, fake_llm, topic, score, session_id=None):
    fake_llm("What is a list in Python?")
    question = client.post(
        "/generate-question",
        json={"role": "python-developer", "topic": topic, "difficulty": "easy", "session_id": session_id},
        headers=headers,
    )
    assert question.status_code == 200, question.text

    fake_llm(eval_reply(score))
    evaluation = client.post(
        "/evaluate-answer",
        json={"question_id": question.json()["question_id"], "answer": "My answer."},
        headers=headers,
    )
    assert evaluation.status_code == 200, evaluation.text
    return question.json(), evaluation.json()


def test_empty_history_and_progress(client, auth_headers):
    history = client.get("/history", headers=auth_headers).json()
    assert history["total"] == 0
    assert history["items"] == []

    progress = client.get("/progress", headers=auth_headers).json()
    assert progress["total_answers"] == 0
    assert progress["average_score"] is None
    assert progress["strongest_topic"] is None
    assert progress["weakest_topic"] is None
    assert progress["topics"] == []
    assert progress["trend"] == []


def test_progress_with_two_topics(client, auth_headers, fake_llm):
    ask_and_answer(client, auth_headers, fake_llm, "python", 8)
    ask_and_answer(client, auth_headers, fake_llm, "sql", 4)

    progress = client.get("/progress", headers=auth_headers).json()
    assert progress["total_answers"] == 2
    assert progress["sessions_count"] == 2
    assert progress["average_score"] == 6.0
    assert progress["strongest_topic"]["topic_id"] == "python"
    assert progress["weakest_topic"]["topic_id"] == "sql"
    assert len(progress["topics"]) == 2
    assert [point["score"] for point in progress["trend"]] == [8.0, 4.0]


def test_same_session_counts_once(client, auth_headers, fake_llm):
    first_question, _ = ask_and_answer(client, auth_headers, fake_llm, "python", 7)
    ask_and_answer(
        client, auth_headers, fake_llm, "python", 9, session_id=first_question["session_id"]
    )
    progress = client.get("/progress", headers=auth_headers).json()
    assert progress["total_answers"] == 2
    assert progress["sessions_count"] == 1


def test_history_is_newest_first_and_paginated(client, auth_headers, fake_llm):
    ask_and_answer(client, auth_headers, fake_llm, "python", 8)
    ask_and_answer(client, auth_headers, fake_llm, "sql", 4)

    history = client.get("/history", headers=auth_headers).json()
    assert history["total"] == 2
    assert [item["topic_id"] for item in history["items"]] == ["sql", "python"]
    assert history["items"][0]["created_at"].endswith(("Z", "+00:00"))

    second_page = client.get("/history", params={"limit": 1, "offset": 1}, headers=auth_headers).json()
    assert second_page["total"] == 2
    assert [item["topic_id"] for item in second_page["items"]] == ["python"]


def test_users_cannot_see_each_others_data(client, auth_headers, make_headers, fake_llm):
    ask_and_answer(client, auth_headers, fake_llm, "python", 8)
    other = make_headers("other@example.com")

    assert client.get("/history", headers=other).json()["total"] == 0
    assert client.get("/progress", headers=other).json()["total_answers"] == 0


def test_history_requires_login(client):
    assert client.get("/history").status_code == 401
    assert client.get("/progress").status_code == 401