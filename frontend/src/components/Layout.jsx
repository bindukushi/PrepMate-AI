import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { getHealth } from "../api/client.js";
import { useAuth } from "../context/AuthContext.jsx";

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

function modelStatusText(health) {
  if (health.fine_tuned_active) {
    return "Fine-tuned adapter active (used for evaluating answers)";
  }
  if (health.fine_tuned_requested) {
    if (health.adapter_status === "ready") {
      return "Fine-tuned adapter is set up and loads on first use";
    }
    return `Fine-tuned adapter problem: ${health.adapter_status}`;
  }
  return "Pretrained model (not fine-tuned)";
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
    <div className="rounded-xl bg-navy-soft p-4 text-xs leading-relaxed text-slate-300">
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
          <p className="mt-1">{modelStatusText(health)}</p>
          <p className="mt-1">{health.llm_loaded ? "Model loaded" : "Model loads on first use"}</p>
        </>
      )}
    </div>
  );
}

export default function Layout() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen md:flex">
      <aside className="bg-navy px-4 py-4 md:sticky md:top-0 md:flex md:h-screen md:w-64 md:shrink-0 md:flex-col md:px-5 md:py-7">
        <div className="flex items-center gap-3 md:mb-8">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand text-sm font-bold text-white">
            AI
          </div>
          <div className="text-base font-bold leading-tight text-white">
            Interview
            <br className="hidden md:block" /> Assistant
          </div>
        </div>

        <nav
          className="mt-3 flex gap-2 overflow-x-auto md:mt-0 md:flex-col md:overflow-visible"
          aria-label="Main navigation"
        >
          {NAV_ITEMS.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className={navClass}>
              {item.label}
            </NavLink>
          ))}
          <button
            type="button"
            onClick={logout}
            className="whitespace-nowrap rounded-xl px-4 py-2.5 text-left text-sm font-medium text-slate-300 transition-colors hover:bg-navy-soft hover:text-white md:mt-4"
          >
            Log out
          </button>
        </nav>

        <div className="mt-auto hidden space-y-3 md:block">
          <div className="rounded-xl bg-navy-soft p-4 text-xs text-slate-300">
            <div className="text-slate-400">Signed in as</div>
            <div className="mt-1 break-words text-sm font-semibold text-white">{user?.full_name}</div>
            <div className="break-all">{user?.email}</div>
          </div>
          <BackendStatus />
        </div>
      </aside>

      <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-9">
        <Outlet />
      </main>
    </div>
  );
}