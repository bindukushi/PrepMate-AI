import { Link } from "react-router-dom";

export default function EmptyState({ title, text, linkTo, linkLabel }) {
  return (
    <div className="rounded-2xl bg-white p-10 text-center shadow-sm">
      <h2 className="text-lg font-semibold text-navy">{title}</h2>
      <p className="mx-auto mt-2 max-w-md text-sm text-slate-600">{text}</p>
      {linkTo && (
        <Link
          to={linkTo}
          className="mt-5 inline-block rounded-xl bg-brand px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-dark"
        >
          {linkLabel}
        </Link>
      )}
    </div>
  );
}