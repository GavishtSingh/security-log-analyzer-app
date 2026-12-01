import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { ErrorBox, PageHeader } from "../components";

const MAX_MB = 10;

function Result({ result }) {
  const f = result.log_file;
  return (
    <section className="card mt-6 p-5">
      <h2 className="text-sm font-semibold text-slate-900">{f.filename}</h2>
      <p className="mt-1 text-sm text-slate-500">
        Detected format <span className="font-mono font-semibold text-slate-700">{f.log_format}</span>, processed in{" "}
        {result.seconds.toFixed(2)} s.
      </p>
      <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          ["Lines", f.line_count],
          ["Normalized", f.parsed_count],
          ["Rejected", f.rejected_count],
          ["Alerts", f.alert_count],
        ].map(([label, value]) => (
          <div key={label} className="rounded-lg bg-slate-50 px-3 py-2">
            <div className="text-xs font-semibold uppercase text-slate-500">{label}</div>
            <div className="text-xl font-semibold tabular-nums">{value.toLocaleString()}</div>
          </div>
        ))}
      </div>
      {result.rejected_sample.length > 0 && (
        <div className="mt-4">
          <div className="label">Rejected lines (first {result.rejected_sample.length})</div>
          <ul className="space-y-1 text-xs">
            {result.rejected_sample.map((r) => (
              <li key={r.line_number} className="rounded bg-amber-50 px-2 py-1 font-mono text-amber-900">
                line {r.line_number}: {r.reason} — {r.raw}
              </li>
            ))}
          </ul>
        </div>
      )}
      <div className="mt-5 flex flex-wrap gap-2">
        <Link className="btn-primary" to={`/alerts?log_file_id=${f.id}`}>View alerts for this file</Link>
        <Link className="btn-secondary" to={`/events?log_file_id=${f.id}`}>Browse events</Link>
      </div>
    </section>
  );
}

export default function Upload() {
  const [file, setFile] = useState(null);
  const [format, setFormat] = useState("");
  const [year, setYear] = useState(String(new Date().getFullYear()));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  async function run(action) {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await action());
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function upload(event) {
    event.preventDefault();
    if (!file) return;
    if (file.size > MAX_MB * 1024 * 1024) {
      setError(`The file is larger than ${MAX_MB} MB.`);
      return;
    }
    const form = new FormData();
    form.append("file", file);
    if (format) form.append("log_format", format);
    if (year) form.append("year", year);
    run(() => api("/api/logs/upload", { method: "POST", form }));
  }

  return (
    <>
      <PageHeader title="Upload logs" subtitle="Linux auth.log or syslog, Apache/Nginx access logs, or JSON lines. Up to 10 MB." />
      <ErrorBox error={error} />
      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={upload} className="card p-5 lg:col-span-2">
          <label className="label" htmlFor="file">Log file</label>
          <input id="file" type="file" className="input mb-4" accept=".log,.txt,.json,.jsonl,text/plain"
                 onChange={(e) => setFile(e.target.files[0] || null)} />
          <div className="mb-5 grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label" htmlFor="format">Format</label>
              <select id="format" className="input" value={format} onChange={(e) => setFormat(e.target.value)}>
                <option value="">Detect automatically</option>
                <option value="syslog">Linux syslog / auth.log</option>
                <option value="apache">Apache / Nginx access log</option>
                <option value="json">JSON lines</option>
              </select>
            </div>
            <div>
              <label className="label" htmlFor="year">Year (syslog lines have none)</label>
              <input id="year" type="number" min="1970" max="2100" className="input" value={year}
                     onChange={(e) => setYear(e.target.value)} />
            </div>
          </div>
          <button className="btn-primary" disabled={!file || busy}>{busy ? "Processing…" : "Upload and analyse"}</button>
        </form>

        <section className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900">Attack simulator</h2>
          <p className="mb-4 mt-1 text-sm text-slate-500">
            Generates a log with normal activity plus attacks the rules should catch, then analyses it like an upload.
          </p>
          <div className="flex flex-col gap-2">
            <button className="btn-secondary" disabled={busy}
                    onClick={() => run(() => api("/api/simulator/auth", { method: "POST" }))}>
              Simulate SSH attacks (auth.log)
            </button>
            <button className="btn-secondary" disabled={busy}
                    onClick={() => run(() => api("/api/simulator/web", { method: "POST" }))}>
              Simulate a web scan (access.log)
            </button>
          </div>
        </section>
      </div>
      {result && <Result result={result} />}
    </>
  );
}
