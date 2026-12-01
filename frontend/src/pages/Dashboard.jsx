import { Link } from "react-router-dom";
import { api } from "../api";
import { Empty, ErrorBox, PageHeader, SeverityBadge, StatusBadge, formatTime, useLoad } from "../components";

const SEVERITY_BAR = { CRITICAL: "bg-red-600", HIGH: "bg-orange-500", MEDIUM: "bg-amber-400", LOW: "bg-slate-400" };

function Stat({ label, value, tone = "text-slate-900" }) {
  return (
    <div className="card px-5 py-4">
      <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</div>
      <div className={`mt-1 text-3xl font-semibold tabular-nums ${tone}`}>{value.toLocaleString()}</div>
    </div>
  );
}

export default function Dashboard() {
  const stats = useLoad(() => api("/api/dashboard"), []);
  const recent = useLoad(() => api("/api/alerts?limit=6"), []);
  const d = stats.data;

  return (
    <>
      <PageHeader title="Dashboard" subtitle="Alerts and log activity across every uploaded file." />
      <ErrorBox error={stats.error || recent.error} />
      {d && (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Stat label="Log files" value={d.files} />
            <Stat label="Events" value={d.events} />
            <Stat label="Open alerts" value={d.open_alerts} tone="text-sky-700" />
            <Stat label="Critical" value={d.by_severity.CRITICAL} tone="text-red-600" />
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-3">
            <section className="card p-5">
              <h2 className="mb-4 text-sm font-semibold text-slate-900">Alerts by severity</h2>
              {["CRITICAL", "HIGH", "MEDIUM", "LOW"].map((sev) => {
                const count = d.by_severity[sev];
                const width = d.alerts ? Math.max(count ? 4 : 0, (count / d.alerts) * 100) : 0;
                return (
                  <div key={sev} className="mb-3">
                    <div className="mb-1 flex justify-between text-sm">
                      <span className="font-medium text-slate-700">{sev}</span>
                      <span className="tabular-nums text-slate-500">{count}</span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-100">
                      <div className={`h-2 rounded-full ${SEVERITY_BAR[sev]}`} style={{ width: `${width}%` }} />
                    </div>
                  </div>
                );
              })}
              <h2 className="mb-3 mt-6 text-sm font-semibold text-slate-900">Triage status</h2>
              <div className="space-y-2">
                {Object.entries(d.by_status).map(([status, count]) => (
                  <div key={status} className="flex items-center justify-between gap-3 rounded-lg bg-slate-50 px-3 py-2 text-sm">
                    <StatusBadge value={status} />
                    <span className="tabular-nums font-semibold">{count}</span>
                  </div>
                ))}
              </div>
            </section>

            <section className="card p-5">
              <h2 className="mb-4 text-sm font-semibold text-slate-900">MITRE ATT&amp;CK techniques</h2>
              {d.by_technique.length === 0 ? (
                <Empty>No alerts yet.</Empty>
              ) : (
                <ul className="space-y-3">
                  {d.by_technique.map((t) => (
                    <li key={t.id} className="flex items-start justify-between gap-3">
                      <div>
                        <div className="font-mono text-xs font-semibold text-sky-700">{t.id}</div>
                        <div className="text-sm text-slate-800">{t.name}</div>
                        <div className="text-xs text-slate-500">{t.tactic}</div>
                      </div>
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 text-sm font-semibold tabular-nums">{t.count}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="card p-5">
              <h2 className="mb-4 text-sm font-semibold text-slate-900">Top source IPs</h2>
              {d.top_ips.length === 0 ? (
                <Empty>No alerts yet.</Empty>
              ) : (
                <ul className="space-y-2">
                  {d.top_ips.map((ip) => (
                    <li key={ip.ip} className="flex flex-wrap justify-between gap-x-3 rounded-lg bg-slate-50 px-3 py-2 text-sm">
                      <span className="break-all font-mono">{ip.ip}</span>
                      <span className="whitespace-nowrap tabular-nums font-semibold">
                        {ip.count} {ip.count === 1 ? "alert" : "alerts"}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </>
      )}

      <section className="card mt-6 overflow-hidden">
        <div className="flex items-center justify-between px-5 py-4">
          <h2 className="text-sm font-semibold text-slate-900">Latest alerts</h2>
          <Link to="/alerts" className="text-sm font-medium text-sky-700 hover:underline">View all</Link>
        </div>
        {recent.data?.items.length === 0 && (
          <Empty>
            No alerts yet. <Link className="text-sky-700 underline" to="/upload">Upload a log file</Link> to start.
          </Empty>
        )}
        <ul>
          {recent.data?.items.map((alert) => (
            <li key={alert.id} className="border-t border-slate-100">
              <Link to={`/alerts/${alert.id}`} className="flex flex-wrap items-center gap-3 px-5 py-3 hover:bg-slate-50">
                <SeverityBadge value={alert.severity} />
                <span className="min-w-0 flex-1 truncate text-sm font-medium text-slate-800">{alert.title}</span>
                <StatusBadge value={alert.status} />
                <span className="text-xs text-slate-500">{formatTime(alert.created_at)}</span>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
