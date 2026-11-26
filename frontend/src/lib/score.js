/** Colors and labels for scores. Each score also gets a text label, so color is never the only signal. */

export function scoreColor(score) {
  if (score >= 8) return "#047857";
  if (score >= 5) return "#2563EB";
  return "#B45309";
}

export function scoreBadgeClass(score) {
  if (score >= 8) return "bg-emerald-50 text-emerald-800";
  if (score >= 5) return "bg-blue-50 text-blue-800";
  return "bg-amber-50 text-amber-800";
}

export function scoreLabel(score) {
  if (score >= 8) return "Strong";
  if (score >= 5) return "Partial";
  return "Needs work";
}

export function formatTime(iso) {
  return new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
}

/** Turns the /progress trend into chart points labelled with each answer's overall number. */
export function buildTrendData(progress, maxPoints = 30) {
  if (!progress) return [];
  const trend = progress.trend.slice(-maxPoints);
  const firstNumber = progress.total_answers - trend.length + 1;
  return trend.map((point, index) => ({
    label: `#${firstNumber + index}`,
    score: point.score,
  }));
}