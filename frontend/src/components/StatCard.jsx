const ACCENTS = {
  brand: { border: "border-brand", text: "text-brand-dark" },
  teal: { border: "border-accent-teal", text: "text-accent-teal" },
  violet: { border: "border-accent-violet", text: "text-accent-violet" },
  amber: { border: "border-accent-amber", text: "text-accent-amber" },
};

export default function StatCard({ label, value, hint, accent = "brand" }) {
  const style = ACCENTS[accent];
  return (
    <div className={`rounded-2xl border-t-4 bg-white p-5 shadow-sm ${style.border}`}>
      <div className="text-sm font-medium text-slate-600">{label}</div>
      <div className={`mt-1.5 text-3xl font-bold ${style.text}`}>{value}</div>
      {hint && <div className="mt-1 text-xs text-slate-600">{hint}</div>}
    </div>
  );
}