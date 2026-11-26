import { useCallback, useEffect, useState } from "react";
import {
  evaluateAnswer,
  generateQuestion,
  getErrorMessage,
  getRoles,
  getTopics,
} from "../api/client.js";
import ErrorBanner from "../components/ErrorBanner.jsx";
import PageHeader from "../components/Pageheader.jsx";
import ScoreRing from "../components/ScoreRing.jsx";

const DIFFICULTIES = ["easy", "medium", "hard"];
const MAX_ANSWER_LENGTH = 5000;

function BulletList({ items }) {
  if (!items.length) return <p className="text-sm">None listed.</p>;
  return (
    <ul className="list-disc space-y-1 pl-5 text-sm">
      {items.map((item, index) => (
        <li key={index}>{item}</li>
      ))}
    </ul>
  );
}

function ThinkingNote({ text }) {
  return (
    <div
      className="mt-4 flex items-start gap-3 rounded-xl bg-brand-light px-4 py-3 text-sm text-navy"
      role="status"
    >
      <span
        className="mt-0.5 inline-block h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-brand border-t-transparent motion-reduce:animate-none"
        aria-hidden="true"
      />
      <span>
        {text} The model runs on your own computer. On a laptop CPU the first request can take
        several minutes while the model loads.
      </span>
    </div>
  );
}

export default function Practice() {
  const [roles, setRoles] = useState([]);
  const [topics, setTopics] = useState([]);
  const [roleId, setRoleId] = useState("");
  const [topicId, setTopicId] = useState("");
  const [difficulty, setDifficulty] = useState("medium");

  const [sessionId, setSessionId] = useState(null);
  const [question, setQuestion] = useState(null); // { id, text, topicId, topicName, difficulty }
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState(null);
  const [asked, setAsked] = useState([]);

  const [busy, setBusy] = useState(null); // null | "question" | "evaluate"
  const [error, setError] = useState("");
  const [loadError, setLoadError] = useState("");

  const loadRoles = useCallback(async () => {
    try {
      const data = await getRoles();
      setRoles(data);
      setRoleId((previous) => previous || data[0]?.id || "");
      setLoadError("");
    } catch (err) {
      setLoadError(getErrorMessage(err));
    }
  }, []);

  useEffect(() => {
    loadRoles();
  }, [loadRoles]);

  useEffect(() => {
    if (!roleId) return undefined;
    let cancelled = false;
    getTopics(roleId)
      .then((data) => {
        if (cancelled) return;
        setTopics(data);
        setTopicId((previous) =>
          data.some((topic) => topic.id === previous) ? previous : data[0]?.id ?? ""
        );
      })
      .catch((err) => {
        if (!cancelled) setLoadError(getErrorMessage(err));
      });
    return () => {
      cancelled = true;
    };
  }, [roleId]);

  function startNewSession() {
    setSessionId(null);
    setQuestion(null);
    setAnswer("");
    setResult(null);
    setAsked([]);
    setError("");
  }

  function handleRoleChange(event) {
    setRoleId(event.target.value);
    startNewSession(); // a session belongs to one role
  }

  async function handleGenerate() {
    setError("");
    setBusy("question");
    try {
      const topic = topics.find((item) => item.id === topicId);
      const data = await generateQuestion({
        role: roleId,
        topic: topicId,
        difficulty,
        avoid_questions: asked.slice(-5),
        session_id: sessionId,
      });
      setSessionId(data.session_id);
      setQuestion({
        id: data.question_id,
        text: data.question,
        topicId,
        topicName: topic?.name ?? topicId,
        difficulty,
      });
      setAsked((previous) => [...previous, data.question]);
      setAnswer("");
      setResult(null);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  async function handleEvaluate() {
    if (!question || !answer.trim()) return;
    setError("");
    setBusy("evaluate");
    try {
      const data = await evaluateAnswer({
        question_id: question.id,
        answer: answer.trim(),
      });
      setResult(data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  function startFollowUp() {
    if (!result?.follow_up_question_id) return;
    setQuestion((previous) => ({
      ...previous,
      id: result.follow_up_question_id,
      text: result.follow_up_question,
    }));
    setAsked((previous) => [...previous, result.follow_up_question]);
    setAnswer("");
    setResult(null);
    setError("");
  }

  const isBusy = busy !== null;
  const canGenerate = !isBusy && roleId && topicId;
  const canEvaluate = !isBusy && question && answer.trim().length > 0;

  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader
        title="Practice interview"
        subtitle="Choose a topic, answer the question, and get scored feedback. Your answers are saved."
        action={
          sessionId ? (
            <button
              type="button"
              onClick={startNewSession}
              disabled={isBusy}
              className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Start a new session
            </button>
          ) : null
        }
      />

      <ErrorBanner message={loadError} onRetry={loadRoles} />

      <section className="rounded-2xl bg-white p-6 shadow-sm">
        <h2 className="text-base font-semibold text-navy">1. Choose what to practice</h2>

        <div className="mt-4">
          <label htmlFor="role" className="mb-1.5 block text-sm font-medium text-slate-700">
            Job role
          </label>
          <select
            id="role"
            value={roleId}
            onChange={handleRoleChange}
            disabled={isBusy}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm focus:border-brand focus:outline-2 focus:outline-brand sm:w-72"
          >
            {roles.map((role) => (
              <option key={role.id} value={role.id}>
                {role.name}
              </option>
            ))}
          </select>
        </div>

        <div className="mt-5">
          <div className="mb-1.5 text-sm font-medium text-slate-700">Topic</div>
          <div className="flex flex-wrap gap-2">
            {topics.map((topic) => (
              <button
                key={topic.id}
                type="button"
                title={topic.description}
                aria-pressed={topicId === topic.id}
                disabled={isBusy}
                onClick={() => setTopicId(topic.id)}
                className={`rounded-full px-4 py-2 text-sm font-medium transition-colors disabled:opacity-60 ${
                  topicId === topic.id
                    ? "bg-brand text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-brand-light"
                }`}
              >
                {topic.name}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-5">
          <div className="mb-1.5 text-sm font-medium text-slate-700">Difficulty</div>
          <div className="inline-flex rounded-xl bg-slate-100 p-1">
            {DIFFICULTIES.map((level) => (
              <button
                key={level}
                type="button"
                aria-pressed={difficulty === level}
                disabled={isBusy}
                onClick={() => setDifficulty(level)}
                className={`rounded-lg px-4 py-1.5 text-sm font-medium capitalize transition-colors disabled:opacity-60 ${
                  difficulty === level ? "bg-white text-brand-dark shadow-sm" : "text-slate-700"
                }`}
              >
                {level}
              </button>
            ))}
          </div>
        </div>

        <button
          type="button"
          onClick={handleGenerate}
          disabled={!canGenerate}
          className="mt-6 min-h-11 rounded-xl bg-brand px-6 py-2.5 text-sm font-semibold text-white hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-50"
        >
          {busy === "question" ? "Generating..." : question ? "New question" : "Generate question"}
        </button>

        {busy === "question" && <ThinkingNote text="Writing your question." />}
      </section>

      <div className="mt-4">
        <ErrorBanner message={error} />
      </div>

      {question && (
        <section className="mt-2 rounded-2xl bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-base font-semibold text-navy">2. Question</h2>
            <span className="rounded-full bg-brand-light px-3 py-1 text-xs font-medium text-brand-dark">
              {question.topicName}
            </span>
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium capitalize text-slate-700">
              {question.difficulty}
            </span>
          </div>
          <p className="mt-4 text-lg font-medium leading-relaxed text-slate-900">{question.text}</p>

          <label htmlFor="answer" className="mt-6 block text-base font-semibold text-navy">
            3. Your answer
          </label>
          <textarea
            id="answer"
            value={answer}
            onChange={(event) => setAnswer(event.target.value)}
            maxLength={MAX_ANSWER_LENGTH}
            rows={10}
            disabled={isBusy}
            placeholder="Type your answer here, as you would explain it in an interview..."
            className="mt-2 w-full resize-y rounded-xl border border-slate-300 p-4 text-sm leading-relaxed focus:border-brand focus:outline-2 focus:outline-brand disabled:bg-slate-50"
          />
          <div className="mt-1 flex flex-wrap items-center justify-between gap-3">
            <span className="text-xs text-slate-600">
              {answer.length} / {MAX_ANSWER_LENGTH} characters
            </span>
            <button
              type="button"
              onClick={handleEvaluate}
              disabled={!canEvaluate}
              className="min-h-11 rounded-xl bg-brand px-6 py-2.5 text-sm font-semibold text-white hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-50"
            >
              {busy === "evaluate" ? "Evaluating..." : "Submit answer"}
            </button>
          </div>

          {busy === "evaluate" && <ThinkingNote text="Evaluating your answer." />}
        </section>
      )}

      {result && (
        <section className="mt-4 rounded-2xl bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold text-navy">4. Evaluation</h2>

          <div className="mt-4 flex flex-wrap items-start gap-6">
            <ScoreRing score={result.score} />
            <div className="min-w-0 flex-1 basis-72">
              <h3 className="text-sm font-semibold text-slate-700">Feedback</h3>
              <p className="mt-1 text-sm leading-relaxed">{result.feedback}</p>
            </div>
          </div>

          <div className="mt-6 grid gap-4 md:grid-cols-2">
            <div className="rounded-xl bg-emerald-50 p-4 text-emerald-900">
              <h3 className="mb-2 text-sm font-semibold text-emerald-800">What was correct</h3>
              <BulletList items={result.correct_points} />
            </div>
            <div className="rounded-xl bg-amber-50 p-4 text-amber-900">
              <h3 className="mb-2 text-sm font-semibold text-amber-800">What was missing</h3>
              <BulletList items={result.missing_points} />
            </div>
          </div>

          <div className="mt-4 rounded-xl bg-blue-50 p-4 text-blue-900">
            <h3 className="mb-2 text-sm font-semibold text-blue-800">Improved sample answer</h3>
            <p className="whitespace-pre-wrap text-sm leading-relaxed">{result.improved_answer}</p>
          </div>

          {result.follow_up_question_id && (
            <div className="mt-4 rounded-xl border border-slate-200 p-4">
              <h3 className="text-sm font-semibold text-slate-700">Follow-up question</h3>
              <p className="mt-1 text-sm">{result.follow_up_question}</p>
              <button
                type="button"
                onClick={startFollowUp}
                disabled={isBusy}
                className="mt-3 rounded-lg bg-brand-light px-4 py-2 text-sm font-semibold text-brand-dark hover:bg-blue-200 disabled:opacity-50"
              >
                Answer this follow-up
              </button>
            </div>
          )}

          <p className="mt-5 text-xs text-slate-600">
            Saved to your history. Evaluated by {result.llm_name} (
            {result.fine_tuned_active ? "fine-tuned" : "pretrained, not fine-tuned"}). Uploaded
            notes were not used. AI feedback can be wrong, so double-check important points.
          </p>
        </section>
      )}
    </div>
  );
}