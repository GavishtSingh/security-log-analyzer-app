import { useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth";
import { ErrorBox, PageHeader, useLoad } from "../components";

function RuleCard({ rule, editable, onSaved }) {
  const [threshold, setThreshold] = useState(rule.threshold);
  const [windowSeconds, setWindowSeconds] = useState(rule.window_seconds);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const dirty = Number(threshold) !== rule.threshold || Number(windowSeconds) !== rule.window_seconds;

  async function save(body) {
    setError("");
    setSaved(false);
    try {
      onSaved(await api(`/api/rules/${rule.id}`, { method: "PATCH", json: body }));
      setSaved(true);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className={`card p-5 ${rule.enabled ? "" : "opacity-60"}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900">{rule.name}</h2>
          <div className="font-mono text-xs text-slate-500">{rule.code}</div>
        </div>
        <a href={rule.technique.url} target="_blank" rel="noreferrer" className="text-right">
          <div className="font-mono text-sm font-semibold text-sky-700 hover:underline">{rule.technique.id}</div>
          <div className="text-xs text-slate-500">{rule.technique.tactic}</div>
        </a>
      </div>
      <p className="mt-3 text-sm text-slate-700">{rule.description}</p>
      <p className="mt-2 text-xs text-slate-500">Response: {rule.recommendation}</p>
      {error && <p className="mt-3 text-sm text-red-700">{error}</p>}
      <div className="mt-4 flex flex-wrap items-end gap-3">
        <div>
          <label className="label" htmlFor={`t${rule.id}`}>Threshold</label>
          <input id={`t${rule.id}`} type="number" min="1" max="1000" className="input w-28" disabled={!editable}
                 value={threshold} onChange={(e) => { setThreshold(e.target.value); setSaved(false); }} />
        </div>
        <div>
          <label className="label" htmlFor={`w${rule.id}`}>Window (seconds)</label>
          <input id={`w${rule.id}`} type="number" min="1" max="86400" className="input w-36" disabled={!editable}
                 value={windowSeconds} onChange={(e) => { setWindowSeconds(e.target.value); setSaved(false); }} />
        </div>
        {editable && (
          <>
            <button className="btn-primary" disabled={!dirty}
                    onClick={() => save({ threshold: Number(threshold), window_seconds: Number(windowSeconds) })}>
              Save
            </button>
            <button className="btn-secondary" onClick={() => save({ enabled: !rule.enabled })}>
              {rule.enabled ? "Disable" : "Enable"}
            </button>
          </>
        )}
        {saved && <span className="text-sm text-emerald-700">Saved. Applies to the next upload.</span>}
      </div>
    </section>
  );
}

export default function Rules() {
  const { isAdmin } = useAuth();
  const { data, error, reload } = useLoad(() => api("/api/rules"), []);
  return (
    <>
      <PageHeader title="Detection rules"
                  subtitle={isAdmin ? "Tune thresholds and time windows. Changes apply to files uploaded afterwards."
                    : "Only administrators can change rule settings."} />
      <ErrorBox error={error} />
      <div className="grid gap-4 xl:grid-cols-2">
        {data?.map((rule) => <RuleCard key={`${rule.id}-${rule.threshold}-${rule.window_seconds}-${rule.enabled}`}
                                       rule={rule} editable={isAdmin} onSaved={reload} />)}
      </div>
    </>
  );
}
