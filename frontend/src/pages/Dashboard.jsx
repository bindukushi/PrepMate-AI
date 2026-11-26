import { Link } from "react-router-dom";
import { getHistory, getProgress } from "../api/client.js";
import EmptyState from "../components/EmptyState.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";
import PageHeader from "../components/Pageheader.jsx";
import ScoreTrendChart from "../components/ScoreTrendChart.jsx";
import StatCard from "../components/StatCard.jsx";
import TopicBars from "../components/TopicBars.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import useAsync from "../hooks/useAsync.js";
import { buildTrendData, scoreBadgeClass } from "../lib/score.js";

// Defined outside the component so its identity never changes between renders.
const loadRecent = () => getHistory({ limit: 3 });

export default function Dashboard() {
  const { user } = useAuth();
  const progress = useAsync(getProgress);
  const recent = useAsync(loadRecent);

  const stats = progress.data;
  const total = stats?.total_answers ?? 0;
  const firstName = user?.full_name?.split(" ")[0] ?? "there";
  const show = (value) => (progress.loading ? "..." : value);

  return (
    <div>
      <PageHeader
        title={`Welcome back, ${firstName}`}
        subtitle="Practice technical interview questions and get scored feedback."
        action={
          <Link
            to="/practice"
            className="rounded-xl bg-brand px-5 py-3 text-sm font-semibold text-white hover:bg-brand-dark"
          >
            Start practice
          </Link>
        }
      />

      <ErrorBanner message={progress.error} onRetry={progress.reload} />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Questions answered" value={show(total)} accent="brand" />
        <StatCard
          label="Average score"
          value={show(stats?.average_score != null ? stats.average_score.toFixed(1) : "-")}
          hint={stats?.average_score != null ? "out of 10" : "No answers yet"}
          accent="teal"
        />
        <StatCard
          label="Strongest topic"
          value={show(stats?.strongest_topic?.name ?? "-")}
          hint={
            stats?.strongest_topic
              ? `${stats.strongest_topic.average.toFixed(1)} / 10 average`
              : undefined
          }
          accent="violet"
        />
        <StatCard
          label="Needs practice"
          value={show(stats?.weakest_topic?.name ?? "-")}
          hint={
            stats?.weakest_topic
              ? `${stats.weakest_topic.average.toFixed(1)} / 10 average`
              : "Needs 2+ topics"
          }
          accent="amber"
        />
      </div>

      {!progress.loading && !progress.error && total === 0 && (
        <div className="mt-6">
          <EmptyState
            title="No answers yet"
            text="Generate a question on the Practice page and submit an answer. Your score trend and topic breakdown will appear here."
            linkTo="/practice"
            linkLabel="Go to Practice"
          />
        </div>
      )}

      {stats && total > 0 && (
        <>
          <div className="mt-6 grid gap-4 lg:grid-cols-2">
            <section className="rounded-2xl bg-white p-6 shadow-sm">
              <h2 className="mb-4 text-base font-semibold text-navy">Score trend (last 10 answers)</h2>
              <ScoreTrendChart data={buildTrendData(stats, 10)} />
            </section>
            <section className="rounded-2xl bg-white p-6 shadow-sm">
              <h2 className="mb-4 text-base font-semibold text-navy">Topic average scores</h2>
              <TopicBars topics={stats.topics} />
            </section>
          </div>

          <section className="mt-6 rounded-2xl bg-white p-6 shadow-sm">
            <h2 className="mb-4 text-base font-semibold text-navy">Recent answers</h2>
            <ErrorBanner message={recent.error} onRetry={recent.reload} />
            <ul className="divide-y divide-slate-100">
              {(recent.data?.items ?? []).map((item) => (
                <li key={item.answer_id} className="flex flex-wrap items-center gap-3 py-3 text-sm">
                  <span
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${scoreBadgeClass(item.score)}`}
                  >
                    {item.score.toFixed(1)} / 10
                  </span>
                  <span className="rounded-full bg-brand-light px-3 py-1 text-xs font-medium text-brand-dark">
                    {item.topic_name}
                  </span>
                  <span className="min-w-0 flex-1 basis-60 truncate">{item.question}</span>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  );
}