import { useCallback, useState } from "react";
import { getHistory } from "../api/client.js";
import EmptyState from "../components/EmptyState.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import PageHeader from "../components/Pageheader.jsx";
import useAsync from "../hooks/useAsync.js";
import { formatTime, scoreBadgeClass } from "../lib/score.js";

const PAGE_SIZE = 20;

export default function History() {
  const [offset, setOffset] = useState(0);
  const loader = useCallback(() => getHistory({ limit: PAGE_SIZE, offset }), [offset]);
  const { data, loading, error, reload } = useAsync(loader);

  const items = data?.items ?? [];
  const total = data?.total ?? 0;
  const from = total === 0 ? 0 : offset + 1;
  const to = Math.min(offset + PAGE_SIZE, total);

  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader
        title="Interview history"
        subtitle="Every answer you submit is saved. Click one to see the question, your answer and the feedback."
      />

      <ErrorBanner message={error} onRetry={reload} />

      {loading && !data && <p className="text-sm text-slate-600">Loading history...</p>}

      {!loading && !error && total === 0 && (
        <EmptyState
          title="No history yet"
          text="Answers you submit on the Practice page will be listed here."
          linkTo="/practice"
          linkLabel="Go to Practice"
        />
      )}

      {items.length > 0 && (
        <>
          <div className="space-y-3">
            {items.map((item) => (
              <details key={item.answer_id} className="rounded-2xl bg-white shadow-sm">
                <summary className="flex cursor-pointer flex-wrap items-center gap-3 p-4">
                  <span
                    className={`rounded-full px-3 py-1 text-sm font-semibold ${scoreBadgeClass(item.score)}`}
                  >
                    {item.score.toFixed(1)} / 10
                  </span>
                  <span className="rounded-full bg-brand-light px-3 py-1 text-xs font-medium text-brand-dark">
                    {item.topic_name}
                  </span>
                  <span className="text-xs capitalize text-slate-600">{item.difficulty}</span>
                  <span className="min-w-0 flex-1 basis-60 truncate text-sm font-medium">
                    {item.question}
                  </span>
                  <span className="text-xs text-slate-600">{formatTime(item.created_at)}</span>
                </summary>

                <div className="space-y-4 border-t border-slate-100 p-4 text-sm">
                  <div>
                    <h3 className="font-semibold text-slate-700">Question</h3>
                    <p className="mt-1">{item.question}</p>
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-700">Your answer</h3>
                    <p className="mt-1 whitespace-pre-wrap">{item.answer}</p>
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-700">Feedback</h3>
                    <p className="mt-1">{item.feedback}</p>
                  </div>
                  <div className="rounded-xl bg-blue-50 p-4 text-blue-900">
                    <h3 className="font-semibold text-blue-800">Improved sample answer</h3>
                    <p className="mt-1 whitespace-pre-wrap">{item.improved_answer}</p>
                  </div>
                  <p className="text-xs text-slate-600">
                    {item.llm_name} ({item.fine_tuned_active ? "fine-tuned" : "pretrained, not fine-tuned"})
                  </p>
                </div>
              </details>
            ))}
          </div>

          <div className="mt-5 flex flex-wrap items-center justify-between gap-3 text-sm text-slate-600">
            <span>
              Showing {from} to {to} of {total}
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                disabled={offset === 0 || loading}
                className="rounded-xl border border-slate-300 bg-white px-4 py-2 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                Newer
              </button>
              <button
                type="button"
                onClick={() => setOffset(offset + PAGE_SIZE)}
                disabled={offset + PAGE_SIZE >= total || loading}
                className="rounded-xl border border-slate-300 bg-white px-4 py-2 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                Older
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}