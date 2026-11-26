"""API tests for meta, question generation and evaluation (fake model, fake database)."""

QUESTION_REPLY = '"Question: What is a decorator in Python?"'

EVAL_REPLY = (
    "```json\n"
    '{"score": 11, "correct_points": ["a"], "missing_points": "b", '
    '"feedback": "Good start.", "improved_answer": "A better answer.", '
    '"follow_up_question": "What is functools.wraps?"}\n'
    "```"
)


def make_question(client, headers, fake_llm, session_id=None):
    fake_llm(QUESTION_REPLY)
    response = client.post(
        "/generate-question",
        json={
            "role": "python-developer",
            "topic": "python",
            "difficulty": "easy",
            "session_id": session_id,
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_health_is_honest_about_the_model(client):
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["fine_tuned_active"] is False
    assert body["llm_loaded"] is False


def test_roles(client):
    response = client.get("/roles")
    assert response.status_code == 200
    assert response.json()[0]["id"] == "python-developer"


def test_topics_all_six(client):
    ids = {topic["id"] for topic in client.get("/topics").json()}
    assert ids == {"python", "oop", "sql", "dbms", "dsa", "fastapi"}


def test_topics_unknown_role(client):
    assert client.get("/topics", params={"role": "nope"}).status_code == 404


def test_generate_requires_login(client):
    response = client.post(
        "/generate-question", json={"role": "python-developer", "topic": "python"}
    )
    assert response.status_code == 401


def test_generate_unknown_topic(client, auth_headers):
    response = client.post(
        "/generate-question",
        json={"role": "python-developer", "topic": "cooking"},
        headers=auth_headers,
    )
    assert response.status_code == 400


def test_generate_cleans_output_and_saves(client, auth_headers, fake_llm):
    body = make_question(client, auth_headers, fake_llm)
    assert body["question"] == "What is a decorator in Python?"
    assert body["question_id"] >= 1
    assert body["session_id"] >= 1
    assert body["fine_tuned_active"] is False


def test_generate_reuses_session(client, auth_headers, fake_llm):
    first = make_question(client, auth_headers, fake_llm)
    second = make_question(client, auth_headers, fake_llm, session_id=first["session_id"])
    assert second["session_id"] == first["session_id"]
    assert second["question_id"] != first["question_id"]


def test_generate_rejects_other_users_session(client, auth_headers, make_headers, fake_llm):
    first = make_question(client, auth_headers, fake_llm)
    other = make_headers("other@example.com")
    fake_llm(QUESTION_REPLY)
    response = client.post(
        "/generate-question",
        json={"role": "python-developer", "topic": "python", "session_id": first["session_id"]},
        headers=other,
    )
    assert response.status_code == 404


def test_evaluate_parses_clamps_and_saves(client, auth_headers, fake_llm):
    question = make_question(client, auth_headers, fake_llm)
    fake_llm(EVAL_REPLY)

    response = client.post(
        "/evaluate-answer",
        json={"question_id": question["question_id"], "answer": "It wraps a function."},
        headers=auth_headers,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["score"] == 10.0
    assert body["missing_points"] == ["b"]
    assert body["improved_answer"] == "A better answer."
    assert body["follow_up_question_id"] is not None

    history = client.get("/history", headers=auth_headers).json()
    assert history["total"] == 1
    assert history["items"][0]["question"] == "What is a decorator in Python?"
    assert history["items"][0]["answer"] == "It wraps a function."


def test_evaluate_unknown_question(client, auth_headers):
    response = client.post(
        "/evaluate-answer",
        json={"question_id": 9999, "answer": "Anything"},
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_evaluate_other_users_question(client, auth_headers, make_headers, fake_llm):
    question = make_question(client, auth_headers, fake_llm)
    other = make_headers("other@example.com")
    fake_llm(EVAL_REPLY)
    response = client.post(
        "/evaluate-answer",
        json={"question_id": question["question_id"], "answer": "Not my question"},
        headers=other,
    )
    assert response.status_code == 404


def test_evaluate_retries_then_502_and_saves_nothing(client, auth_headers, fake_llm):
    question = make_question(client, auth_headers, fake_llm)
    counter = {"calls": 0}
    fake_llm("this is not json", counter)

    response = client.post(
        "/evaluate-answer",
        json={"question_id": question["question_id"], "answer": "An answer."},
        headers=auth_headers,
    )
    assert response.status_code == 502
    assert counter["calls"] == 2
    assert client.get("/history", headers=auth_headers).json()["total"] == 0


def test_evaluate_rejects_empty_answer(client, auth_headers):
    response = client.post(
        "/evaluate-answer",
        json={"question_id": 1, "answer": "   "},
        headers=auth_headers,
    )
    assert response.status_code == 422