import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export default function ScoreTrendChart({ data, height = 260 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 8, right: 16, left: -16, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
        <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#475569" }} />
        <YAxis domain={[0, 10]} tick={{ fontSize: 12, fill: "#475569" }} />
        <Tooltip
          formatter={(value) => [`${value} / 10`, "Score"]}
          labelFormatter={(label) => `Answer ${label}`}
        />
        <Line
          type="monotone"
          dataKey="score"
          stroke="#2563EB"
          strokeWidth={3}
          dot={{ r: 4, fill: "#2563EB" }}
          activeDot={{ r: 6 }}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}