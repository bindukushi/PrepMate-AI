import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { getHealth } from "../api/client.js";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/practice", label: "Practice" },
  { to: "/history", label: "History" },
  { to: "/progress", label: "Progress" },
  { to: "/notes", label: "Upload Notes" },
];

function navClass({ isActive }) {
  return [
    "whitespace-nowrap rounded-xl px-4 py-2.5 text-sm font-medium transition-colors",
    isActive ? "bg-brand text-white" : "text-slate-300 hover:bg-navy-soft hover:text-white",
  ].join(" ");
}

function BackendStatus() {
  const [health, setHealth] = useState(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    let cancelled = false;

    function check() {
      getHealth()
        .then((data) => {
          if (cancelled) return;
          setHealth(data);
          setOffline(false);
        })
        .catch(() => {
          if (!cancelled) setOffline(true);
        });
    }

    check();
    const timer = setInterval(check, 30000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, []);

  return (
    <div className="mt-auto hidden rounded-xl bg-navy-soft p-4 text-xs leading-relaxed text-slate-300 md:block">
      <div className="flex items-center gap-2 font-semibold text-white">
        <span
          className={`inline-block h-2.5 w-2.5 rounded-full ${offline ? "bg-red-400" : "bg-emerald-400"}`}
          aria-hidden="true"
        />
        {offline ? "Backend offline" : health ? "Backend online" : "Checking backend..."}
      </div>
      {health && !offline && (
        <>
          <p className="mt-2 break-words">{health.llm_name}</p>
          <p className="mt-1">
            {health.fine_tuned_active
              ? "Fine-tuned model active"
              : "Pretrained model (not fine-tuned)"}
          </p>
          <p className="mt-1">{health.llm_loaded ? "Model loaded" : "Model loads on first use"}</p>
        </>
      )}
    </div>
  );
}
export default function PageHeader({ title, subtitle, action }) {
  return (
    <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 className="text-2xl font-bold text-navy">
          {title}
        </h1>
        {subtitle && (
          <p className="mt-2 text-sm text-slate-500">
            {subtitle}
          </p>
        )}
      </div>

      {action && <div>{action}</div>}
    </div>
  );
}