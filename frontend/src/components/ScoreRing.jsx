import { scoreColor, scoreLabel } from "../lib/score.js";

export default function ScoreRing({ score, size = 120 }) {
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const fraction = Math.min(Math.max(score, 0), 10) / 10;
  const color = scoreColor(score);

  return (
    <div className="text-center">
      <div
        className="relative mx-auto"
        style={{ width: size, height: size }}
        role="img"
        aria-label={`Score ${score.toFixed(1)} out of 10`}
      >
        <svg viewBox="0 0 100 100" className="h-full w-full -rotate-90" aria-hidden="true">
          <circle cx="50" cy="50" r={radius} fill="none" stroke="#E2E8F0" strokeWidth="10" />
          <circle
            cx="50"
            cy="50"
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={circumference * (1 - fraction)}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-3xl font-bold" style={{ color }}>
            {score.toFixed(1)}
          </span>
          <span className="text-xs text-slate-600">out of 10</span>
        </div>
      </div>
      <div className="mt-2 text-sm font-semibold" style={{ color }}>
        {scoreLabel(score)}
      </div>
    </div>
  );
}