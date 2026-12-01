import { Fragment, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, query } from "../api";
import { Empty, ErrorBox, PageHeader, Pager, formatTime, useLoad } from "../components";

const LIMIT = 50;

export default function Events() {
  const [params, setParams] = useSearchParams();
  const logFileId = params.get("log_file_id") || "";
  const eventType = params.get("event_type") || "";
  const q = params.get("q") || "";
  const offset = Number(params.get("offset") || 0);
  const [search, setSearch] = useState(q);
  const [expanded, setExpanded] = useState(null);
  useEffect(() => setSearch(q), [q]);

  const types = useLoad(() => api("/api/events/types"), []);
  const files = useLoad(() => api("/api/logs"), []);
  const { data, error, loading } = useLoad(
    () => api("/api/events" + query({ log_file_id: logFileId, event_type: eventType, q, limit: LIMIT, offset })),
    [logFileId, eventType, q, offset],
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
      <PageHeader title="Events" subtitle="Every normalized log line: one schema for auth, syslog, web and JSON sources." />
      <ErrorBox error={error} />
      <form className="mb-4 flex flex-wrap items-end gap-3"
            onSubmit={(e) => { e.preventDefault(); setFilter("q", search.trim()); }}>
        <div className="min-w-[220px] flex-1">
          <label className="label" htmlFor="q">Search message, user or IP</label>
          <input id="q" className="input" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="e.g. Failed password" />
        </div>
        <div>
          <label className="label" htmlFor="type">Event type</label>
          <select id="type" className="input" value={eventType} onChange={(e) => setFilter("event_type", e.target.value)}>
            <option value="">All</option>
            {types.data?.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="file">Log file</label>
          <select id="file" className="input" value={logFileId} onChange={(e) => setFilter("log_file_id", e.target.value)}>
            <option value="">All files</option>
            {files.data?.map((f) => <option key={f.id} value={f.id}>#{f.id} {f.filename}</option>)}
          </select>
        </div>
        <button className="btn-primary">Search</button>
      </form>

      <div className="card overflow-x-auto">
        <table className="w-full min-w-[860px]">
          <thead>
            <tr>
              <th className="table-head">Time (UTC)</th>
              <th className="table-head">Type</th>
              <th className="table-head">Outcome</th>
              <th className="table-head">Source IP</th>
              <th className="table-head">User</th>
              <th className="table-head">Message</th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((e) => (
              <Fragment key={e.id}>
                <tr className="cursor-pointer hover:bg-slate-50" onClick={() => setExpanded(expanded === e.id ? null : e.id)}>
                  <td className="table-cell whitespace-nowrap text-xs text-slate-600">{formatTime(e.timestamp)}</td>
                  <td className="table-cell font-mono text-xs">{e.event_type}</td>
                  <td className={`table-cell text-xs font-semibold ${e.outcome === "failure" ? "text-red-700" : e.outcome === "success" ? "text-emerald-700" : "text-slate-500"}`}>
                    {e.outcome}
                  </td>
                  <td className="table-cell font-mono text-xs">{e.source_ip || "—"}</td>
                  <td className="table-cell text-xs">{e.username || "—"}</td>
                  <td className="table-cell max-w-md truncate text-xs text-slate-700">
                    {e.http_status ? `${e.http_status} ${e.http_method || ""} ${e.http_path || ""}` : e.message}
                  </td>
                </tr>
                {expanded === e.id && (
                  <tr>
                    <td colSpan={6} className="border-b border-slate-100 bg-slate-950 px-4 py-3 font-mono text-xs text-slate-200">
                      <div className="mb-1 text-slate-500">
                        file #{e.log_file_id}, line {e.line_number}, {e.source_format}{e.host ? `, host ${e.host}` : ""}
                        {e.process ? `, ${e.process}` : ""}
                      </div>
                      <div className="whitespace-pre-wrap break-all">{e.raw}</div>
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
        {!loading && data?.items.length === 0 && <Empty>No events match.</Empty>}
        {data && (
          <Pager total={data.total} limit={LIMIT} offset={offset}
                 onChange={(o) => { const n = new URLSearchParams(params); n.set("offset", o); setParams(n); }} />
        )}
      </div>
    </>
  );
}
