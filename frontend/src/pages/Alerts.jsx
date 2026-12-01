import { Link, useSearchParams } from "react-router-dom";
import { api, query } from "../api";
import { Empty, ErrorBox, PageHeader, Pager, SeverityBadge, StatusBadge, formatTime, useLoad } from "../components";

const LIMIT = 25;

export default function Alerts() {
  const [params, setParams] = useSearchParams();
  const status = params.get("status") || "";
  const severity = params.get("severity") || "";
  const logFileId = params.get("log_file_id") || "";
  const offset = Number(params.get("offset") || 0);

  const { data, error, loading } = useLoad(
    () => api("/api/alerts" + query({ status, severity, log_file_id: logFileId, limit: LIMIT, offset })),
    [status, severity, logFileId, offset],
  );

  function setFilter(key, value) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    next.delete("offset");
    setParams(next);
  }

  return (
    <>
      <PageHeader title="Alerts" subtitle="Explainable alerts from the detection rules, with their MITRE ATT&CK technique." />
      <ErrorBox error={error} />
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <div>
          <label className="label" htmlFor="status">Status</label>
          <select id="status" className="input" value={status} onChange={(e) => setFilter("status", e.target.value)}>
            <option value="">All</option>
            <option value="NEW">New</option>
            <option value="INVESTIGATING">Investigating</option>
            <option value="RESOLVED">Resolved</option>
            <option value="FALSE_POSITIVE">False positive</option>
          </select>
        </div>
        <div>
          <label className="label" htmlFor="severity">Severity</label>
          <select id="severity" className="input" value={severity} onChange={(e) => setFilter("severity", e.target.value)}>
            <option value="">All</option>
            <option value="CRITICAL">Critical</option>
            <option value="HIGH">High</option>
            <option value="MEDIUM">Medium</option>
            <option value="LOW">Low</option>
          </select>
        </div>
        {logFileId && (
          <button className="btn-secondary" onClick={() => setFilter("log_file_id", "")}>
            File #{logFileId} ✕
          </button>
        )}
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full min-w-[760px]">
          <thead>
            <tr>
              <th className="table-head">Severity</th>
              <th className="table-head">Alert</th>
              <th className="table-head">Technique</th>
              <th className="table-head">Events</th>
              <th className="table-head">Status</th>
              <th className="table-head">Last seen</th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((alert) => (
              <tr key={alert.id} className="hover:bg-slate-50">
                <td className="table-cell"><SeverityBadge value={alert.severity} /></td>
                <td className="table-cell">
                  <Link to={`/alerts/${alert.id}`} className="font-medium text-slate-900 hover:text-sky-700 hover:underline">
                    {alert.title}
                  </Link>
                  <div className="text-xs text-slate-500">{alert.rule.name}</div>
                </td>
                <td className="table-cell">
                  <span className="font-mono text-xs font-semibold text-sky-700">{alert.rule.technique.id}</span>
                  <div className="text-xs text-slate-500">{alert.rule.technique.tactic}</div>
                </td>
                <td className="table-cell tabular-nums">{alert.event_count}</td>
                <td className="table-cell"><StatusBadge value={alert.status} /></td>
                <td className="table-cell whitespace-nowrap text-xs text-slate-500">{formatTime(alert.last_seen)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && data?.items.length === 0 && <Empty>No alerts match these filters.</Empty>}
        {data && (
          <Pager total={data.total} limit={LIMIT} offset={offset}
                 onChange={(o) => { const n = new URLSearchParams(params); n.set("offset", o); setParams(n); }} />
        )}
      </div>
    </>
  );
}
