import { getProgress } from "../api/client.js";
import EmptyState from "../components/EmptyState.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import PageHeader from "../components/Pageheader.jsx";
import ScoreTrendChart from "../components/ScoreTrendChart.jsx";
import TopicBars from "../components/TopicBars.jsx";
import useAsync from "../hooks/useAsync.js";
import { buildTrendData } from "../lib/score.js";

export default function Progress() {
  const { data, loading, error, reload } = useAsync(getProgress);
  const total = data?.total_answers ?? 0;

  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="Progress" subtitle="See how your scores change as you practice." />

      <ErrorBanner message={error} onRetry={reload} />

      {loading && !data && <p className="text-sm text-slate-600">Loading progress...</p>}

      {!loading && !error && total === 0 && (
        <EmptyState
          title="Nothing to chart yet"
          text="Submit a few answers on the Practice page and your progress charts will appear here."
          linkTo="/practice"
          linkLabel="Go to Practice"
        />
      )}

      {data && total > 0 && (
        <div className="space-y-4">
          <p className="text-sm text-slate-600">
            {data.total_answers} {data.total_answers === 1 ? "answer" : "answers"} across{" "}
            {data.sessions_count} {data.sessions_count === 1 ? "session" : "sessions"}. The chart
            shows your last {Math.min(data.total_answers, 30)}.
          </p>

          <section className="rounded-2xl bg-white p-6 shadow-sm">
            <h2 className="mb-4 text-base font-semibold text-navy">Score over time</h2>
            <ScoreTrendChart data={buildTrendData(data, 30)} height={300} />
          </section>

          <div className="grid gap-4 lg:grid-cols-2">
            <section className="rounded-2xl bg-white p-6 shadow-sm">
              <h2 className="mb-4 text-base font-semibold text-navy">Topic average scores</h2>
              <TopicBars topics={data.topics} />
            </section>

            <section className="overflow-x-auto rounded-2xl bg-white p-6 shadow-sm">
              <h2 className="mb-4 text-base font-semibold text-navy">Topic summary</h2>
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-600">
                    <th className="py-2 font-medium">Topic</th>
                    <th className="py-2 font-medium">Answers</th>
                    <th className="py-2 font-medium">Average</th>
                  </tr>
                </thead>
                <tbody>
                  {data.topics.map((topic) => (
                    <tr key={topic.topic_id} className="border-b border-slate-100">
                      <td className="py-2.5 font-medium">{topic.name}</td>
                      <td className="py-2.5">{topic.count}</td>
                      <td className="py-2.5">{topic.average.toFixed(1)} / 10</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          </div>
        </div>
      )}
    </div>
  );
}