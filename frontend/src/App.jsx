import { useState } from "react";
import { Navigate, NavLink, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import AlertDetail from "./pages/AlertDetail";
import Alerts from "./pages/Alerts";
import Dashboard from "./pages/Dashboard";
import Events from "./pages/Events";
import Login from "./pages/Login";
import LogFiles from "./pages/LogFiles";
import Rules from "./pages/Rules";
import Upload from "./pages/Upload";
import Users from "./pages/Users";

const NAV = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/upload", label: "Upload logs" },
  { to: "/alerts", label: "Alerts" },
  { to: "/events", label: "Events" },
  { to: "/files", label: "Log files" },
  { to: "/rules", label: "Detection rules" },
  { to: "/users", label: "Users", admin: true },
];

function Shell({ children }) {
  const { session, logout, isAdmin } = useAuth();
  const [open, setOpen] = useState(false);
  const linkClass = ({ isActive }) =>
    `block rounded-lg px-3 py-2 text-sm font-medium transition ${
      isActive ? "bg-slate-800 text-white" : "text-slate-300 hover:bg-slate-800/60 hover:text-white"
    }`;

  return (
    <div className="min-h-screen md:flex">
      <aside className="bg-slate-900 md:sticky md:top-0 md:h-screen md:w-60 md:shrink-0">
        <div className="flex items-center justify-between px-5 py-4 md:block">
          <div>
            <div className="text-base font-semibold text-white">Security Log Analyzer</div>
            <div className="text-xs text-slate-400">SOC console</div>
          </div>
          <button className="text-sm text-slate-300 md:hidden" onClick={() => setOpen(!open)}>
            {open ? "Close" : "Menu"}
          </button>
        </div>
        <nav className={`${open ? "block" : "hidden"} space-y-1 px-3 pb-4 md:block`}>
          {NAV.filter((item) => !item.admin || isAdmin).map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className={linkClass} onClick={() => setOpen(false)}>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className={`${open ? "block" : "hidden"} border-t border-slate-800 px-5 py-4 md:absolute md:bottom-0 md:block md:w-60`}>
          <div className="text-sm text-white">{session.username}</div>
          <div className="mb-3 text-xs text-slate-400">{session.role === "ADMIN" ? "Administrator" : "Analyst"}</div>
          <button className="text-sm font-medium text-sky-300 hover:text-sky-200" onClick={logout}>
            Sign out
          </button>
        </div>
      </aside>
      <main className="min-w-0 flex-1 px-4 py-6 md:px-8 md:py-8">{children}</main>
    </div>
  );
}

export default function App() {
  const { session, isAdmin } = useAuth();
  if (!session) {
    return (
      <Routes>
        <Route path="*" element={<Login />} />
      </Routes>
    );
  }
  return (
    <Shell>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/upload" element={<Upload />} />
        <Route path="/alerts" element={<Alerts />} />
        <Route path="/alerts/:id" element={<AlertDetail />} />
        <Route path="/events" element={<Events />} />
        <Route path="/files" element={<LogFiles />} />
        <Route path="/rules" element={<Rules />} />
        <Route path="/users" element={isAdmin ? <Users /> : <Navigate to="/" replace />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Shell>
  );
}
