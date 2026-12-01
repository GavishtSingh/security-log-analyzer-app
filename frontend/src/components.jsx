import { useCallback, useEffect, useState } from "react";

export const SEVERITY_STYLE = {
  CRITICAL: "bg-red-600 text-white",
  HIGH: "bg-orange-500 text-white",
  MEDIUM: "bg-amber-100 text-amber-900 ring-1 ring-amber-300",
  LOW: "bg-slate-100 text-slate-700 ring-1 ring-slate-300",
};

export const STATUS_STYLE = {
  NEW: "bg-sky-100 text-sky-800 ring-1 ring-sky-300",
  INVESTIGATING: "bg-violet-100 text-violet-800 ring-1 ring-violet-300",
  RESOLVED: "bg-emerald-100 text-emerald-800 ring-1 ring-emerald-300",
  FALSE_POSITIVE: "bg-slate-100 text-slate-600 ring-1 ring-slate-300",
};

export function Badge({ children, className = "" }) {
  return (
    <span className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold ${className}`}>
      {children}
    </span>
  );
}

export function SeverityBadge({ value }) {
  return <Badge className={SEVERITY_STYLE[value] || SEVERITY_STYLE.LOW}>{value}</Badge>;
}

export function StatusBadge({ value }) {
  return <Badge className={STATUS_STYLE[value] || STATUS_STYLE.NEW}>{value.replace("_", " ")}</Badge>;
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

export function ErrorBox({ error }) {
  if (!error) return null;
  return (
    <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800" role="alert">
      {error}
    </div>
  );
}

export function Empty({ children }) {
  return <div className="px-4 py-10 text-center text-sm text-slate-500">{children}</div>;
}

// All times are shown in UTC: the backend stores UTC, and syslog lines without a
// timezone are read as UTC, so the screen matches the raw log text.
export function formatTime(value) {
  if (!value) return "";
  const text = new Date(value).toLocaleString("en-GB", {
    timeZone: "UTC", year: "numeric", month: "short", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false,
  });
  return `${text} UTC`;
}

// Small data-loading hook: returns {data, error, loading, reload}.
export function useLoad(loader, deps) {
  const [state, setState] = useState({ data: null, error: "", loading: true });
  const run = useCallback(() => {
    setState((s) => ({ ...s, loading: true }));
    loader()
      .then((data) => setState({ data, error: "", loading: false }))
      .catch((err) => setState({ data: null, error: err.message, loading: false }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => {
    run();
  }, [run]);
  return { ...state, reload: run };
}

export function Pager({ total, limit, offset, onChange }) {
  if (total <= limit) return null;
  const page = Math.floor(offset / limit) + 1;
  const pages = Math.ceil(total / limit);
  return (
    <div className="flex items-center justify-between px-4 py-3 text-sm text-slate-600">
      <span>
        {offset + 1}–{Math.min(offset + limit, total)} of {total.toLocaleString()}
      </span>
      <div className="flex items-center gap-2">
        <button className="btn-secondary" disabled={page <= 1} onClick={() => onChange(offset - limit)}>
          Previous
        </button>
        <span>
          Page {page} / {pages}
        </span>
        <button className="btn-secondary" disabled={page >= pages} onClick={() => onChange(offset + limit)}>
          Next
        </button>
      </div>
    </div>
  );
}
