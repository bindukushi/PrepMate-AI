const BAR_COLORS = [
  "bg-brand-dark",
  "bg-brand",
  "bg-accent-teal",
  "bg-accent-violet",
  "bg-accent-amber",
];

export default function TopicBars({ topics }) {
  return (
    <div className="space-y-4">
      {topics.map((topic, index) => {
        const percent = Math.round(topic.average * 10);
        return (
          <div key={topic.topic_id}>
            <div className="mb-1.5 flex justify-between text-sm">
              <span className="font-medium">
                {topic.name}{" "}
                <span className="font-normal text-slate-600">
                  ({topic.count} {topic.count === 1 ? "answer" : "answers"})
                </span>
              </span>
              <strong>{topic.average.toFixed(1)} / 10</strong>
            </div>
            <div
              className="h-2.5 rounded-full bg-slate-200"
              role="progressbar"
              aria-valuenow={percent}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-label={`${topic.name} average score`}
            >
              <div
                className={`h-2.5 rounded-full ${BAR_COLORS[index % BAR_COLORS.length]}`}
                style={{ width: `${percent}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}